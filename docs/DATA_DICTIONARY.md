# Data dictionary and quality rules

The pipeline extracts one record per product from the Books to Scrape demo catalogue.

| Column | Type | Required | Rule |
|---|---|---:|---|
| title | text | yes | Non-empty product title |
| price | decimal text | yes | Numeric, non-negative GBP amount |
| availability | text | yes | Availability label from the source |
| rating | integer | yes | Integer from 1 to 5 |
| product_url | URL text | yes | Absolute product URL; unique key |
| source_page | integer | yes | Positive catalogue page number |

## Storage

- CSV is intended for analysts and spreadsheet tools.
- SQLite is the local analytical store.
- product_url is the primary key, so re-running the pipeline updates records instead of duplicating them.
- extracted_at is maintained by SQLite and records the latest successful upsert.

## Known limitations

This is a portfolio demonstration against a purpose-built practice website. It does not guarantee completeness if the source changes its HTML. The crawler stops on request failure or an empty page and logs the event. For a real client source, obtain permission, review terms and robots policy, agree request limits, and add source-specific monitoring.
