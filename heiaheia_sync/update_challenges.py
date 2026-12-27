
import argparse
import json
import logging
import math
import sys
from pathlib import Path

import firebase_admin
from firebase_admin import credentials, db
from playwright.sync_api import sync_playwright

from read_heiaheia import read_distance


BASE_DIR = Path(__file__).resolve().parent

PROFILE_DIR = BASE_DIR / "heiaheia_profile"
CONFIG_FILE = BASE_DIR / "challenges.json"
CREDENTIALS_FILE = BASE_DIR / "firebase-service-account.json"

DATABASE_URL = "https://villikerho-matkahaaste-default-rtdb.europe-west1.firebasedatabase.app/"


def init_firebase():

    cred = credentials.Certificate(
        str(CREDENTIALS_FILE)
    )

    firebase_admin.initialize_app(
        cred,
        {"databaseURL": DATABASE_URL}
    )


def update_firebase(challenge_id, distance_km, dry_run):

    if not math.isfinite(distance_km) or distance_km < 0:
        raise ValueError(
            f"Invalid distance: {distance_km}"
        )

    ref = db.reference(
        f"challenges/{challenge_id}/travelled_km"
    )

    old_distance = ref.get()

    if old_distance is None:
        raise RuntimeError(
            f"Firebase distance field not found: {challenge_id}"
        )

    if old_distance == distance_km:

        logging.info(
            "%s: No change (%.2f km)",
            challenge_id,
            distance_km
        )

        return

    if distance_km < old_distance:

        logging.warning(
            "%s: Distance decreased: %.2f -> %.2f km",
            challenge_id,
            old_distance,
            distance_km
        )

    logging.info(
        "%s: %.2f -> %.2f km",
        challenge_id,
        old_distance,
        distance_km
    )

    if dry_run:
        logging.info("DRY RUN: Firebase not updated")
        return

    ref.set(distance_km)

    logging.info("Firebase updated successfully")


def main():

    parser = argparse.ArgumentParser(
        description="Synchronize HeiaHeia challenges with Firebase"
    )

    parser.add_argument(
        "--visible",
        action="store_true",
        help="Show browser window"
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="Print HeiaHeia debug information"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Do not modify Firebase"
    )

    parser.add_argument(
        "--challenge",
        help="Update only the specified challenge ID"
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s"
    )

    with CONFIG_FILE.open(encoding="utf-8") as f:
        config = json.load(f)

    challenges = [
        challenge
        for challenge in config["challenges"]
        if challenge.get("enabled", True)
        and (
            args.challenge is None
            or challenge["id"] == args.challenge
        )
    ]

    if not challenges:
        logging.warning("No active matching challenges")
        return 1

    init_firebase()

    failed = 0

    with sync_playwright() as p:

        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=not args.visible,
            viewport={
                "width": 1280,
                "height": 900
            },
            locale="fi-FI"
        )

        try:

            page = (
                context.pages[0]
                if context.pages
                else context.new_page()
            )

            for challenge in challenges:

                challenge_id = challenge["id"]
                name = challenge["name"]

                logging.info("Reading challenge: %s", name)

                try:

                    page.goto(
                        challenge["url"],
                        wait_until="domcontentloaded",
                        timeout=60000
                    )

                    #distance_km = read_distance(
                    #    page,
                    #    challenge["team"],
                    #    args.debug
                    #)
                    
                    distance_km = read_distance(
                        page,
                        team_name=challenge["team"],
                        heiaheia_id=challenge["heiaheia_id"],
                        debug=args.debug
                    )

                    update_firebase(
                        challenge_id,
                        distance_km,
                        args.dry_run
                    )

                except Exception:

                    failed += 1

                    logging.exception(
                        "Failed to update challenge: %s",
                        challenge_id
                    )

        finally:
            context.close()

    logging.info(
        "Finished: %d successful, %d failed",
        len(challenges) - failed,
        failed
    )

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
