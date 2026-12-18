# Kenya Labour Market Intelligence

An end-to-end Python, SQL and Streamlit portfolio project for exploring job-advert demand, locations, experience levels and requested skills in Kenya.

## Why this project
Jobseekers, recruiters and workforce planners need structured evidence about what employers request. This project turns job-advert text into an analysable dataset and interactive skills dashboard.

## Current capabilities
- Reproducible demonstration dataset generator (1,200 synthetic adverts).
- CSV upload for a real, properly sourced dataset.
- Data validation and transparent keyword-based skill extraction.
- Sector, location, experience and posting-date filters.
- Skill frequency, job-demand and posting-trend visualisations.
- Downloadable filtered data.
- SQL schema for a relational job-postings and extracted-skills store.
- Automated tests for data quality, analytics and SQLite persistence.

## Ingest current Kenya job adverts (API)

The project includes an optional API ingestion script for current Kenya job adverts from [Headcount Labs](https://headcountlabs.com/countries/kenya/). The provider documents a bearer-token Jobs API, cursor pagination and a monthly free record allowance. Review the provider's current [API documentation](https://headcountlabs.com/docs/code-samples/) and [terms/licence](https://headcountlabs.com/docs/) before use; availability, pricing and permitted redistribution can change.

1. Create an API key with the provider.
2. Set it as an environment variable (do not commit the key):
   - PowerShell: `$env:HEADCOUNTLABS_API_KEY="your_key"`
   - macOS/Linux: `export HEADCOUNTLABS_API_KEY="your_key"`
3. Install dependencies, then run a small first pull:
   ```bash
   python sync_jobs.py --max-pages 2 --page-size 100
   ```
4. The sync script upserts records into `data/jobs.sqlite3` (one row per canonical job ID), records sync history, and exports the full latest snapshot to `data/job_postings.csv`. Re-running it is safe: unchanged IDs are not duplicated, changed records are updated, and new IDs are inserted. Restart Streamlit; the dashboard loads the saved CSV instead of generating demo data.

The default is deliberately limited to 2 pages (up to 200 records). Increase it only after checking API usage and allowance. Each row retains its source and public posting URL. Do not publish a redistributed raw dataset unless the provider's licence and each source's attribution rules allow it. For Streamlit Cloud, add `HEADCOUNTLABS_API_KEY` under **App settings → Secrets** only if you intend to run ingestion in the hosted environment; do not put secrets in GitHub.

## Repeatable local sync\n\nUse the SQLite database as the durable local store and the CSV as the dashboard interchange file. The database and downloaded data are excluded from Git by `.gitignore`. To inspect the stored snapshot or sync log, import `load_jobs` and `sync_history` from `storage.py`. The current sync command performs a bounded current-jobs refresh; the provider also documents a dedicated changes feed for a later incremental-sync enhancement.\n\n## Incremental updates and expired adverts

After the initial load, start the changes feed from the timestamp captured immediately before that first load. Example:

```bash
python sync_changes.py --since 2026-12-18T00:00:00Z --max-pages 5 --limit 500
```

Use the actual RFC3339 timestamp you recorded before your initial backfill, not the example timestamp. The first run stores the provider's opaque resume cursor in SQLite; subsequent runs resume automatically without `--since`. Each page's events and cursor checkpoint are committed together. Event IDs are deduplicated, created/updated jobs are upserted, and expired jobs are retained with `is_active=False`. The dashboard hides expired records by default and lets you include them for historical analysis. Do not run a changes feed until you have completed the initial job load and chosen the correct start timestamp.

## Official Kenya context

For national labour-market indicators and government context, consult the [Kenya Labour Market Information System (KLMIS)](https://labourmarket.go.ke/), its [data-source notes](https://labourmarket.go.ke/data-sources/) and [job-vacancy intelligence](https://labourmarket.go.ke/vacancies_intelligence/). KLMIS describes its inputs as a mix of KNBS Labour Force Survey data, government administrative records, special surveys and job-board vacancy data. This project is an independent portfolio analysis, not an official KLMIS product.

## Run locally
```bash
cd kenya-labour-market-intelligence
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python generate_data.py
streamlit run app.py
```

Run tests with `pytest -q`.

## Data integrity
The bundled dataset is **entirely synthetic**. It is for software demonstration and testing, not a representation of actual vacancies, salaries, employer demand or the Kenyan labour market. The dashboard labels this clearly.

To analyse real adverts, upload a CSV matching the schema. Collect only publicly accessible information where permitted by the source's terms, robots policy and applicable law. Prefer official APIs, open datasets or explicit permission. Respect rate limits; do not bypass logins, paywalls, CAPTCHAs or technical restrictions. Minimise personal data and never collect applicant CVs or contact details for this project.

## Schema
See `sql/schema.sql`. The main table stores job advert metadata and description; `job_skills` stores one extracted skill per advert.

## Limitations and next steps
- Keyword extraction is explainable but cannot reliably understand context, synonyms or negation.
- Job advert counts are not equivalent to unique vacancies or total employment.
- The current sample has no salary estimates; salary analysis should only be added when a reliable source provides comparable, disclosed salary data.
- Next iteration: source registry, occupation taxonomy, skill co-occurrence and time-series comparisons.

## Stack
Python, pandas, NumPy, SQL, Streamlit, Plotly, pytest.
