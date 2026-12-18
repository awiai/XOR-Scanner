
import asyncio
import random
import string
from pathlib import Path
from playwright.async_api import async_playwright

BASE_DIR = Path(__file__).parent

AVAILABLE_FILE = BASE_DIR / "available.txt"
EXISTS_FILE = BASE_DIR / "exists.txt"
UNKNOWN_FILE = BASE_DIR / "unknown.txt"
CHECKED_FILE = BASE_DIR / "checked.txt"

CHARACTERS = string.ascii_lowercase + string.digits

CHECK_LIMIT = 50
DELAY_MIN = 4
DELAY_MAX = 6

def read_file(path):
    if path.exists():
        return set(path.read_text().splitlines())
    return set()

def save(path, username):
    with path.open("a") as file:
        file.write(username + "\n")

def generate_username(checked):
    while True:
        username = "".join(
            random.choices(CHARACTERS, k=3)
        )
        if username not in checked:
            return username

async def main():
    checked = read_file(CHECKED_FILE)

    print("=" * 35)
    print("       XOR TELLONYM SCANNER")
    print("=" * 35)
    print("Checked before:", len(checked))

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            headless=True
        )

        page = await browser.new_page(
            user_agent="Mozilla/5.0"
        )

        for number in range(CHECK_LIMIT):
            username = generate_username(checked)
            url = f"https://tellonym.me/{username}"

            print(f"\n[{number + 1}/{CHECK_LIMIT}] @{username}")

            try:
                response = await page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=30000
                )

                status = response.status if response else 0

                await page.wait_for_timeout(1500)

                body = await page.locator("body").inner_text()
                body_lower = body.lower()

                print("STATUS:", status)

                if status in (403, 429):
                    print("[UNKNOWN] Access restricted")
                    save(UNKNOWN_FILE, username)
                    save(CHECKED_FILE, username)
                    checked.add(username)

                    print("Stopping to avoid repeated requests.")
                    break

                elif status == 404 or (
                    "this user does not exist" in body_lower
                ):
                    print("[NOT FOUND - CANDIDATE]")
                    save(AVAILABLE_FILE, username)

                elif status == 200:
                    print("[EXISTS OR PAGE FOUND]")
                    save(EXISTS_FILE, username)

                else:
                    print("[UNKNOWN]")
                    save(UNKNOWN_FILE, username)

            except Exception as error:
                print("[UNKNOWN]", str(error)[:150])
                save(UNKNOWN_FILE, username)

            save(CHECKED_FILE, username)
            checked.add(username)

            await asyncio.sleep(
                random.uniform(DELAY_MIN, DELAY_MAX)
            )

        await browser.close()

    print("\nFinished.")
    print("Results saved in text files.")

if __name__ == "__main__":
    asyncio.run(main())
