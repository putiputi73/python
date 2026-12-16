"""Optional PostgreSQL sink for extracted book records.

Set DATABASE_URL to a PostgreSQL connection string to enable this destination.
"""
from __future__ import annotations

import os
from dataclasses import asdict
from typing import Sequence

import psycopg

from src.pipeline import Book


CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS books (
    title TEXT NOT NULL,
    price NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    availability TEXT NOT NULL,
    rating SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    product_url TEXT PRIMARY KEY,
    source_page INTEGER NOT NULL CHECK (source_page > 0),
    extracted_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""

UPSERT = """
INSERT INTO books (title, price, availability, rating, product_url, source_page)
VALUES (%(title)s, %(price)s, %(availability)s, %(rating)s, %(product_url)s, %(source_page)s)
ON CONFLICT (product_url) DO UPDATE SET
    title = EXCLUDED.title,
    price = EXCLUDED.price,
    availability = EXCLUDED.availability,
    rating = EXCLUDED.rating,
    source_page = EXCLUDED.source_page,
    extracted_at = CURRENT_TIMESTAMP
"""


def save_postgres(books: Sequence[Book], database_url: str | None = None) -> int:
    """Upsert records into PostgreSQL and return the number submitted."""
    connection_string = database_url or os.getenv("DATABASE_URL")
    if not connection_string:
        raise ValueError("Provide a database URL or set the DATABASE_URL environment variable.")

    with psycopg.connect(connection_string) as connection:
        with connection.cursor() as cursor:
            cursor.execute(CREATE_TABLE)
            if books:
                cursor.executemany(UPSERT, [asdict(book) for book in books])
    return len(books)
