# Enterprise Web Data Pipeline

A portfolio-grade Python ETL project demonstrating respectful web extraction, resilient HTTP requests, data normalization, validation, persistent storage, and analytics.

**Demo source:** [Books to Scrape](https://books.toscrape.com/), a website purpose-built for scraping practice. Only use crawlers on sources where you have permission and have reviewed the terms and robots policy.

## Capabilities

- Paginated catalogue crawling with configurable request pacing.
- Bounded retries for transient HTTP failures and network errors.
- Extraction of title, price, availability, rating, product URL, and source page.
- CSV and SQLite storage with idempotent upserts.
- Optional PostgreSQL warehouse sink using DATABASE_URL.
- Streamlit dashboard with summary metrics, charts, title search, and CSV export.
- Unit tests for parsing and database persistence.
- Docker packaging and GitHub Actions CI.

## Architecture

```text
Demo website -> HTTP fetcher -> HTML parser -> normalized records
                                                |-> CSV
                                                |-> SQLite -> Streamlit dashboard
                                                |-> PostgreSQL (optional)
```

## Local setup

Python 3.10+ is required.

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Run a small, controlled extraction:

```bash
python -m src.pipeline --max-pages 3
```

Run the complete demo catalogue (50 pages; keep the default request delay):

```bash
python -m src.pipeline
```

Choose output paths:

```bash
python -m src.pipeline --max-pages 5 --csv data/books.csv --db data/books.sqlite
```

## Optional PostgreSQL

Set a PostgreSQL connection string in your environment. Never commit credentials.

```bash
# macOS/Linux
export DATABASE_URL='postgresql://user:password@localhost:5432/books'

# Windows PowerShell
$env:DATABASE_URL='postgresql://user:password@localhost:5432/books'

python -m src.pipeline --max-pages 3
```

The pipeline creates the books table if needed and upserts on product_url.

## Analytics dashboard

After extracting data, launch the dashboard:

```bash
streamlit run dashboard.py
```

The dashboard reads data/books.sqlite and shows record counts, average price, average rating, price distribution, availability, searchable records, and filtered CSV export.

## Docker

Run the extraction container:

```bash
docker compose run --rm scraper
```

Start the dashboard container:

```bash
docker compose up -d dashboard
```

Open http://localhost:8501. The Compose file mounts ./data so local database and CSV outputs persist.

## Tests

```bash
python -m unittest discover -s tests -v
```

GitHub Actions runs this test suite on pushes and pull requests targeting main.

## Data dictionary

| Field | Type | Meaning |
|---|---|---|
| title | text | Product title |
| price | decimal | Listed price in GBP |
| availability | text | Source availability label |
| rating | integer | Star rating, 1–5 |
| product_url | URL | Unique product identifier |
| source_page | integer | Catalogue page number |
| extracted_at | timestamp | Latest successful database upsert |

## Engineering decisions

- **Polite crawling:** sequential requests, configurable delay (minimum one second), identifiable user-agent.
- **Resilience:** bounded retry policy for transient responses.
- **Data integrity:** required-field checks and rating constraints.
- **Idempotency:** product URL is the primary key in both database sinks.
- **Separation of concerns:** extraction, parsing, persistence, and presentation are separated.
- **Credential hygiene:** PostgreSQL credentials are read from environment variables.

## Scope and production considerations

This is a portfolio demonstration against a practice website, not a turnkey commercial scraping service. Before using it for a client workload, add source-specific integration tests, monitoring and alerting, a documented retention policy, database migrations, and deployment-specific secret management. Respect site terms, robots.txt, copyright, rate limits, and applicable laws.