# Enterprise Web Data Pipeline

A production-minded web data extraction and ETL project built with Python. It demonstrates respectful crawling, resilient HTTP requests, structured parsing, validation, persistent storage, and reproducible runs.

> **Learning target:** [Books to Scrape](https://books.toscrape.com/), a public demo website designed for scraping practice. Do not point this crawler at sites unless you have permission and have checked their terms and robots policy.

## What it does

- Crawls paginated catalogue pages with configurable request pacing.
- Retries transient HTTP failures with exponential backoff.
- Parses product title, price, availability, rating, and product URL.
- Normalizes records and validates required fields.
- Writes results to CSV and SQLite, with optional PostgreSQL upserts.
- Includes an interactive Streamlit analytics dashboard with filters and CSV export.
- Logs progress and failures; supports a page limit for controlled runs.
- Includes unit tests for parsing and normalization.

## Architecture

```text
HTTP source -> Fetcher -> Parser -> Normalizer -> CSV / SQLite
                    \-> structured logs
```

## Quick start

Python 3.10+ and pip. Docker is optional.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m src.pipeline --max-pages 3
```

Run all catalogue pages (be considerate and keep the default delay):

```bash
python -m src.pipeline
```

Optional PostgreSQL destination (set a connection string in the environment; do not commit credentials):\n\n```bash\n# macOS/Linux\nexport DATABASE_URL='postgresql://user:password@localhost:5432/books'\n# PowerShell\n$env:DATABASE_URL='postgresql://user:password@localhost:5432/books'\npython -m src.pipeline --max-pages 3\n```\n\nChoose output locations:

```bash
python -m src.pipeline --max-pages 5 --csv data/books.csv --db data/books.sqlite
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Docker

Build and run the default three-page extraction:

```bash
docker compose run --rm scraper
```

The Compose setup mounts the local data directory so CSV and SQLite outputs persist on your machine. Start the dashboard with `docker compose up -d dashboard` and open `http://localhost:8501`. Run extraction with `docker compose run --rm scraper`. You can also build directly with `docker build -t web-data-pipeline .`.

## Developer commands

If GNU Make is installed, use `make install`, `make test`, `make run`, or `make docker-run`.

## Continuous integration

GitHub Actions runs the unit test suite on pushes and pull requests targeting `main`. See the Actions tab for the latest run status.

## Dashboard\n\nThe Streamlit dashboard reads the local SQLite database and displays extraction volume, average price, average rating, price distribution, availability, searchable records, and CSV export. Run it locally with `streamlit run dashboard.py`.\n\n## Data model

| Field | Type | Description |
|---|---|---|
| title | string | Product title |
| price | decimal string | Listed price, e.g. £51.77 |
| availability | string | Availability text |
| rating | integer | Star rating, 1–5 |
| product_url | string | Absolute product URL |
| source_page | integer | Catalogue page number |

## Engineering decisions

- **Polite by default:** one request at a time, configurable delay, clear user-agent.
- **Resilience:** bounded retries for transient responses and network errors.
- **Idempotent storage:** SQLite uses the product URL as a primary key and updates existing rows.
- **Separation of concerns:** fetching, parsing, storage, and orchestration are separate modules.
- **No secrets:** configuration is supplied through CLI flags; no credentials are required.

## Next production upgrades

1. Add Docker and a scheduled GitHub Actions workflow.
2. Add structured metrics and run summaries.
3. Add PostgreSQL storage and a migration layer.
4. Add integration tests with recorded HTML fixtures.
5. Add a dashboard for extraction quality and catalogue trends.

## Disclaimer

This repository is an engineering portfolio demonstration, not a commercial scraping service. Respect site terms, robots.txt, copyright, rate limits, and applicable laws.
