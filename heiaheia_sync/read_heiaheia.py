
import argparse
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


PROFILE_DIR = Path(__file__).resolve().parent / "heiaheia_profile"
DEFAULT_TEAM = "Team Villikerho Sport Club"


def read_distance(page, team_name, debug=False):

    # Find the meter belonging to the specified team.
    meter = page.locator("div.r_-meter__content").filter(
        has=page.locator(
            "div.r_-meter__company-name"
        ).get_by_text(team_name, exact=True)
    )

    # Find the distance element inside the meter.
    distance = meter.locator("div.r_-meter__value")

    distance.wait_for(
        state="visible",
        timeout=30000
    )

    text = distance.inner_text().strip()

    if debug:
        print(f"Team: {team_name}", file=sys.stderr)
        print(f"Raw value: {repr(text)}", file=sys.stderr)

    # Parse the distance value.
    match = re.fullmatch(
        r"(\d[\d\s.,]*)\s*km",
        text
    )

    if not match:
        raise RuntimeError(
            f"Invalid distance value: {text}"
        )

    value = re.sub(r"\s+", "", match.group(1))
    value = value.replace(",", ".")

    distance_km = float(value)

    return distance_km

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

                distance_km = read_distance(
                    page,
                    args.team,
                    args.debug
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

