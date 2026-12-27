
import argparse
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


PROFILE_DIR = Path(__file__).resolve().parent / "heiaheia_profile"
DEFAULT_TEAM = "Team Villikerho Sport Club"

def read_distance(page, team_name, heiaheia_id, debug=False):

    if type(heiaheia_id) is not int or heiaheia_id <= 0:
        raise ValueError(
            f"Invalid HeiaHeia ID: {heiaheia_id!r}"
        )

    challenge = page.locator(
        f"div.r_-meter-box-target-{heiaheia_id}"
    )
    
    challenge = page.locator(
        f"div.r_-meter-box-target-{heiaheia_id}"
    )

    challenge.wait_for(
        state="attached",
        timeout=30000
    )

    challenge_name = challenge.locator(
        "div.r_-meter__title"
    ).text_content().strip()

    meter = challenge.locator(
        "div.r_-meter__content"
    ).filter(
        has=page.locator(
            "div.r_-meter__company-name"
        ).get_by_text(team_name, exact=True)
    )

    distance = meter.locator(
        "div.r_-meter__value"
    )

    distance.wait_for(
        state="attached",
        timeout=30000
    )

    text = distance.text_content().strip()

    if debug:
        print(
            f"HeiaHeia ID: {heiaheia_id}",
            file=sys.stderr
        )
        print(
            f"Challenge: {challenge_name}",
            file=sys.stderr
        )
        print(
            f"Team: {team_name}",
            file=sys.stderr
        )
        print(
            f"Raw value: {repr(text)}",
            file=sys.stderr
        )

    match = re.fullmatch(
        r"(\d[\d\s.,]*)\s*km",
        text
    )

    if not match:
        raise RuntimeError(
            f"Invalid distance value: {text}"
        )

    value = re.sub(
        r"\s+", "", match.group(1)
    ).replace(",", ".")

    return float(value)


def main():

    parser = argparse.ArgumentParser(
        description="Read challenge distance from HeiaHeia"
    )

    parser.add_argument(
        "--url",
        required=True,
        help="HeiaHeia challenge URL"
    )

    parser.add_argument(
        "--heiaheia-id",
        type=int,
        required=True,
        help="HeiaHeia challenge ID"
    )

    parser.add_argument(
        "--team",
        default=DEFAULT_TEAM,
        help="Team name"
    )

    parser.add_argument(
        "--login",
        action="store_true",
        help="Log in manually and save browser session"
    )

    parser.add_argument(
        "--visible",
        action="store_true",
        help="Show browser window"
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="Print DOM element contents"
    )

    args = parser.parse_args()

    try:

        with sync_playwright() as p:

            context = p.chromium.launch_persistent_context(
                user_data_dir=str(PROFILE_DIR),
                headless=not (args.visible or args.login),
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

                page.goto(
                    args.url,
                    wait_until="domcontentloaded",
                    timeout=60000
                )

                if args.login:
                    input(
                        "Log in to HeiaHeia, open the challenge "
                        "and press Enter..."
                    )

                #distance_km = read_distance(
                #    page,
                #    args.team,
                #    args.debug
                #)

                distance_km = read_distance(
                    page,
                    team_name=args.team,
                    heiaheia_id=args.heiaheia_id,
                    debug=args.debug
                )

                print(distance_km)

            finally:
                context.close()

    except Exception as error:

        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

