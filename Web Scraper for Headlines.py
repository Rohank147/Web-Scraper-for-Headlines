import requests
from bs4 import BeautifulSoup
import argparse
import csv
import json
import time
import logging
from urllib.parse import urljoin, urlparse
import urllib.robotparser as robotparser
import sys


# -------------------- Logging Setup --------------------
def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s - %(message)s"
    )


# -------------------- CLI Arguments --------------------
def parse_arguments():
    parser = argparse.ArgumentParser(description="Web Scraper for Headlines")

    parser.add_argument("--url", nargs="+", required=True,
                        help="Website URL(s) to scrape")

    parser.add_argument("--keyword", help="Filter headlines by keyword")

    parser.add_argument("--output", default="output.json",
                        help="Output file name (json or csv)")

    parser.add_argument("--delay", type=int, default=2,
                        help="Delay between requests (seconds)")

    return parser.parse_args()


# -------------------- Robots.txt Check --------------------
def is_allowed(url):
    try:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

        rp = robotparser.RobotFileParser()
        rp.set_url(robots_url)
        rp.read()

        return rp.can_fetch("*", url)

    except Exception:
        return True  # If robots fails, continue cautiously


# -------------------- Scrape Function --------------------
def scrape_headlines(url, keyword=None):
    headlines = []

    try:
        if not is_allowed(url):
            logging.warning(f"Blocked by robots.txt: {url}")
            return headlines

        logging.info(f"Scraping: {url}")
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Collect h1, h2, h3 tags
        for tag in soup.find_all(["h1", "h2", "h3"]):
            title = tag.get_text(strip=True)

            if not title:
                continue

            if keyword and keyword.lower() not in title.lower():
                continue

            link = None
            parent = tag.find_parent("a")
            if parent and parent.get("href"):
                link = urljoin(url, parent.get("href"))

            headlines.append({
                "title": title,
                "url": link if link else url,
            })

    except requests.exceptions.RequestException as e:
        logging.error(f"Request error: {e}")

    except Exception as e:
        logging.error(f"Unexpected error: {e}")

    return headlines


# -------------------- Save Results --------------------
def save_results(data, output_file):
    try:
        if output_file.endswith(".json"):
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            logging.info(f"Saved to {output_file}")

        elif output_file.endswith(".csv"):
            with open(output_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["title", "url"])
                writer.writeheader()
                writer.writerows(data)
            logging.info(f"Saved to {output_file}")

        else:
            logging.error("Output file must be .json or .csv")

    except Exception as e:
        logging.error(f"Error saving file: {e}")


# -------------------- Main --------------------
def main():
    setup_logging()
    args = parse_arguments()

    all_headlines = []

    for url in args.url:
        headlines = scrape_headlines(url, args.keyword)
        all_headlines.extend(headlines)
        time.sleep(args.delay)

    if not all_headlines:
        logging.warning("No headlines found.")
        sys.exit()

    save_results(all_headlines, args.output)


if __name__ == "__main__":
    main()