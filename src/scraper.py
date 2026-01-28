#!/usr/bin/env python3
"""
quote-scraper: Scrapes quotes from quotes.toscrape.com and saves to CSV.

Usage:
    python -m src.scraper [OPTIONS]

Options:
    --pages N       Number of pages to scrape (default: all)
    --output FILE   Output CSV file (default: quotes.csv)
    --tag TAG       Filter quotes by tag
"""

import argparse
import csv
import sys
import time
from dataclasses import dataclass
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://quotes.toscrape.com"


@dataclass
class Quote:
    text: str
    author: str
    tags: list[str]


def fetch_page(url: str) -> BeautifulSoup | None:
    """Fetch a page and return parsed BeautifulSoup object."""
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")
    except requests.RequestException as e:
        print(f"Error fetching {url}: {e}", file=sys.stderr)
        return None


def parse_quotes(soup: BeautifulSoup) -> list[Quote]:
    """Extract quotes from a parsed page."""
    quotes = []
    for quote_div in soup.select("div.quote"):
        text_elem = quote_div.select_one("span.text")
        author_elem = quote_div.select_one("small.author")
        tag_elems = quote_div.select("a.tag")

        if text_elem and author_elem:
            text = text_elem.get_text().strip().strip("\u201c\u201d")
            author = author_elem.get_text().strip()
            tags = [t.get_text().strip() for t in tag_elems]
            quotes.append(Quote(text=text, author=author, tags=tags))

    return quotes


def get_next_page(soup: BeautifulSoup) -> str | None:
    """Get the URL of the next page, if it exists."""
    next_btn = soup.select_one("li.next > a")
    if next_btn and next_btn.get("href"):
        return urljoin(BASE_URL, next_btn["href"])
    return None


def scrape_quotes(
    max_pages: int | None = None,
    tag: str | None = None,
    delay: float = 0.5,
) -> list[Quote]:
    """Scrape quotes from the website."""
    all_quotes = []
    page_num = 1

    if tag:
        url = f"{BASE_URL}/tag/{tag}/"
    else:
        url = BASE_URL

    while url:
        if max_pages and page_num > max_pages:
            break

        print(f"Scraping page {page_num}...", file=sys.stderr)
        soup = fetch_page(url)

        if not soup:
            break

        quotes = parse_quotes(soup)
        all_quotes.extend(quotes)

        url = get_next_page(soup)
        page_num += 1

        if url:
            time.sleep(delay)

    return all_quotes


def save_to_csv(quotes: list[Quote], filename: str) -> None:
    """Save quotes to a CSV file."""
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["text", "author", "tags"])
        for quote in quotes:
            writer.writerow([quote.text, quote.author, "|".join(quote.tags)])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scrape quotes from quotes.toscrape.com"
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=None,
        help="Number of pages to scrape (default: all)",
    )
    parser.add_argument(
        "--output",
        default="quotes.csv",
        help="Output CSV file (default: quotes.csv)",
    )
    parser.add_argument(
        "--tag",
        default=None,
        help="Filter quotes by tag",
    )
    args = parser.parse_args()

    print(f"Starting scrape...", file=sys.stderr)
    quotes = scrape_quotes(max_pages=args.pages, tag=args.tag)

    if not quotes:
        print("No quotes found!", file=sys.stderr)
        sys.exit(1)

    save_to_csv(quotes, args.output)
    print(f"Saved {len(quotes)} quotes to {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
