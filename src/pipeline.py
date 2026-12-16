"""Polite, resilient ETL pipeline for the Books to Scrape demo catalogue."""
from __future__ import annotations

import argparse
import csv
import logging
import os
import re
import sqlite3
import time
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://books.toscrape.com/"
USER_AGENT = "BonfaceMoturi-PortfolioDataPipeline/1.0 (educational project)"


@dataclass(frozen=True)
class Book:
    title: str
    price: str
    availability: str
    rating: int
    product_url: str
    source_page: int


def build_session() -> requests.Session:
    """Create a session with bounded retries for transient server/network errors."""
    session = requests.Session()
    retry = Retry(
        total=4,
        connect=4,
        read=4,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": USER_AGENT})
    return session


def parse_rating(classes: list[str]) -> int:
    """Convert the site's star class into an integer from 1 to 5."""
    labels = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
    for label, value in labels.items():
        if label in classes:
            return value
    return 0


def parse_catalogue(html: str, page_url: str, page_number: int) -> list[Book]:
    """Parse one catalogue page into normalized Book records."""
    soup = BeautifulSoup(html, "html.parser")
    books: list[Book] = []
    for item in soup.select("article.product_pod"):
        link = item.select_one("h3 a")
        price_node = item.select_one(".price_color")
        availability_node = item.select_one(".availability")
        rating_node = item.select_one("p.star-rating")
        if not all((link, price_node, availability_node, rating_node)):
            logging.warning("Skipping incomplete product card on page %s", page_number)
            continue

        title = (link.get("title") or link.get_text(" ", strip=True)).strip()
        href = link.get("href", "")
        price_text = price_node.get_text(" ", strip=True).replace("Â", "")
        try:
            price = str(Decimal(re.sub(r"[^0-9.]", "", price_text)))
        except InvalidOperation:
            logging.warning("Skipping product with invalid price: %s", title)
            continue

        availability = availability_node.get_text(" ", strip=True)
        rating = parse_rating(rating_node.get("class", []))
        product_url = urljoin(page_url, href)
        if not title or rating == 0 or not product_url:
            logging.warning("Skipping invalid product record: %s", title)
            continue

        books.append(Book(title, price, availability, rating, product_url, page_number))
    return books


def fetch_page(session: requests.Session, url: str, timeout: int = 20) -> str:
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    return response.text


def catalogue_urls(max_pages: int | None) -> Iterable[tuple[int, str]]:
    page_number = 1
    while max_pages is None or page_number <= max_pages:
        suffix = "catalogue/page-1.html" if page_number == 1 else f"catalogue/page-{page_number}.html"
        yield page_number, urljoin(BASE_URL, suffix)
        page_number += 1


def save_csv(books: list[Book], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(asdict(books[0]).keys()) if books else list(Book.__dataclass_fields__.keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(asdict(book) for book in books)


def save_sqlite(books: list[Book], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS books (
                title TEXT NOT NULL,
                price TEXT NOT NULL,
                availability TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                product_url TEXT PRIMARY KEY,
                source_page INTEGER NOT NULL,
                extracted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.executemany("""
            INSERT INTO books (title, price, availability, rating, product_url, source_page)
            VALUES (:title, :price, :availability, :rating, :product_url, :source_page)
            ON CONFLICT(product_url) DO UPDATE SET
                title=excluded.title,
                price=excluded.price,
                availability=excluded.availability,
                rating=excluded.rating,
                source_page=excluded.source_page,
                extracted_at=CURRENT_TIMESTAMP
        """, [asdict(book) for book in books])


def run(max_pages: int | None, delay: float, csv_path: Path, db_path: Path, postgres_url: str | None = None) -> int:
    if delay < 1.0:
        raise ValueError("Request delay must be at least 1 second to keep crawling polite.")

    logging.info("Starting catalogue extraction")
    session = build_session()
    records_by_url: dict[str, Book] = {}
    try:
        for page_number, url in catalogue_urls(max_pages):
            logging.info("Fetching page %s: %s", page_number, url)
            try:
                html = fetch_page(session, url)
            except requests.RequestException:
                logging.exception("Request failed on page %s; stopping safely", page_number)
                break

            page_records = parse_catalogue(html, url, page_number)
            if not page_records:
                logging.info("No products found on page %s; stopping", page_number)
                break
            for record in page_records:
                records_by_url[record.product_url] = record
            logging.info("Parsed %s products from page %s", len(page_records), page_number)
            time.sleep(delay)

            # The demo catalogue contains 50 pages. Avoid endless crawling if its layout changes.
            if max_pages is None and page_number >= 50:
                break
    finally:
        session.close()

    books = list(records_by_url.values())
    save_csv(books, csv_path)
    save_sqlite(books, db_path)
    if postgres_url:
        from src.postgres import save_postgres
        save_postgres(books, postgres_url)
        logging.info("Upserted %s records into PostgreSQL", len(books))
    logging.info("Finished: %s unique books saved to CSV and SQLite", len(books))
    return len(books)


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract the Books to Scrape demo catalogue.")
    parser.add_argument("--max-pages", type=int, default=None, help="Maximum pages to fetch (default: all)")
    parser.add_argument("--delay", type=float, default=1.5, help="Seconds between page requests (minimum 1)")
    parser.add_argument("--csv", type=Path, default=Path("data/books.csv"), help="CSV output path")
    parser.add_argument("--db", type=Path, default=Path("data/books.sqlite"), help="SQLite output path")
    parser.add_argument("--postgres-url", default=os.getenv("DATABASE_URL"), help="Optional PostgreSQL URL; defaults to DATABASE_URL")
    args = parser.parse_args()
    if args.max_pages is not None and args.max_pages < 1:
        parser.error("--max-pages must be at least 1")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run(args.max_pages, args.delay, args.csv, args.db, args.postgres_url)


if __name__ == "__main__":
    main()
