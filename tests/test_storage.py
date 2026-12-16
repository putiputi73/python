import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.pipeline import Book, save_sqlite


class SQLiteStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "nested" / "books.sqlite"
        self.book = Book(
            title="Test Book",
            price="12.99",
            availability="In stock",
            rating=4,
            product_url="https://example.com/book-1",
            source_page=1,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_creates_database_and_persists_record(self):
        save_sqlite([self.book], self.db_path)
        with sqlite3.connect(self.db_path) as connection:
            row = connection.execute(
                "SELECT title, price, rating FROM books WHERE product_url = ?",
                (self.book.product_url,),
            ).fetchone()
        self.assertEqual(row, ("Test Book", "12.99", 4))

    def test_repeated_run_updates_instead_of_duplicating(self):
        save_sqlite([self.book], self.db_path)
        updated = Book(
            title="Updated Test Book",
            price="14.50",
            availability="In stock",
            rating=5,
            product_url=self.book.product_url,
            source_page=2,
        )
        save_sqlite([updated], self.db_path)
        with sqlite3.connect(self.db_path) as connection:
            count = connection.execute("SELECT COUNT(*) FROM books").fetchone()[0]
            title = connection.execute("SELECT title FROM books").fetchone()[0]
        self.assertEqual(count, 1)
        self.assertEqual(title, "Updated Test Book")


if __name__ == "__main__":
    unittest.main()
