import unittest

from src.pipeline import parse_catalogue, parse_rating, run
from pathlib import Path
import tempfile


SAMPLE_HTML = """
<article class="product_pod">
  <p class="star-rating Three"></p>
  <h3><a href="../../../book-one_1/index.html" title="Book One">Book One</a></h3>
  <div class="product_price">
    <p class="price_color">£12.99</p>
    <p class="instock availability">In stock</p>
  </div>
</article>
"""


class ParserTests(unittest.TestCase):
    def test_rating_mapping(self):
        self.assertEqual(parse_rating(["star-rating", "Five"]), 5)
        self.assertEqual(parse_rating(["star-rating", "One"]), 1)
        self.assertEqual(parse_rating(["star-rating", "Unknown"]), 0)

    def test_catalogue_record(self):
        records = parse_catalogue(
            SAMPLE_HTML,
            "https://books.toscrape.com/catalogue/page-1.html",
            1,
        )
        self.assertEqual(len(records), 1)
        book = records[0]
        self.assertEqual(book.title, "Book One")
        self.assertEqual(book.price, "12.99")
        self.assertEqual(book.rating, 3)
        self.assertEqual(book.availability, "In stock")
        self.assertEqual(book.source_page, 1)
        self.assertTrue(book.product_url.startswith("https://books.toscrape.com/"))

    def test_empty_page(self):
        self.assertEqual(parse_catalogue("<html></html>", "https://example.com", 2), [])

    def test_request_delay_must_be_at_least_one_second(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(ValueError):
                run(1, 0.5, root / "books.csv", root / "books.sqlite")


if __name__ == "__main__":
    unittest.main()
