import csv
import os
import re
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

URL = "https://www.213games.com.gh/"
CSV_FILE = "draws.csv"
GAMES = ["Jumbo 1", "Magic 3", "Magic 5", "Mega 6", "Mega 7"]


def get_existing_ids():
    if not os.path.isfile(CSV_FILE):
        return set()
    with open(CSV_FILE, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return {(row["game"], row["draw_id"]) for row in reader}


def fetch_draws():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(URL, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(4000)
        body_text = page.inner_text("body")
        browser.close()

    results = []
    for game in GAMES:
        pattern = re.compile(
            rf"{re.escape(game)}\s*ID\s*(\d+)\s*Date\s*([\d\-:\s]+?)\s*Draw\s*(\d+)",
            re.IGNORECASE,
        )
        match = pattern.search(body_text)
        if match:
            results.append(
                {
                    "game": game,
                    "draw_id": match.group(1).strip(),
                    "draw_date": match.group(2).strip(),
                    "numbers": match.group(3).strip(),
                    "recorded_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                }
            )
    return results


def main():
    existing = get_existing_ids()
    latest_draws = fetch_draws()

    if not latest_draws:
        print("No draws parsed from page text. Site layout may still be loading.")
        return

    file_exists = os.path.isfile(CSV_FILE)
    new_rows = [d for d in latest_draws if (d["game"], d["draw_id"]) not in existing]

    if not new_rows:
        print("All fetched draws are already recorded.")
        return

    with open(CSV_FILE, mode="a", newline="", encoding="utf-8") as f:
        fieldnames = ["game", "draw_id", "draw_date", "numbers", "recorded_at_utc"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerows(new_rows)

    print(f"Added {len(new_rows)} new draw(s).")


if __name__ == "__main__":
    main()
