# Kenya Labour Market Intelligence

An end-to-end Python, SQL and Streamlit portfolio project for exploring job-advert demand, locations, experience levels and requested skills in Kenya.

## Why this project
Jobseekers, recruiters and workforce planners need structured evidence about what employers request. This project turns job-advert text into an analysable dataset and interactive skills dashboard.

## Current capabilities
- Reproducible demonstration dataset generator (1,200 synthetic adverts).
- CSV upload for a real, properly sourced dataset.
- Optional published-pay capture and salary transparency analysis, preserving source currency and pay interval without converting or estimating.
- Data validation and transparent keyword-based skill extraction.
- Sector, location, experience and posting-date filters.
- Skill frequency with advert share, role-family classification, skill co-occurrence and monthly skill-demand trends.
- Candidate skills-gap analyser: compare self-declared skills with filtered advert demand, rank missing skills by prevalence and export a CSV learning-priority report.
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

The default is deliberately limited to 2 pages (up to 200 records). Increase it only after checking API usage and allowance. Each row retains its source and public posting URL. When the source publishes pay, the pipeline also retains the disclosed minimum, maximum, currency and interval; unknown pay remains blank. Do not publish a redistributed raw dataset unless the provider's licence and each source's attribution rules allow it. For Streamlit Cloud, add `HEADCOUNTLABS_API_KEY` under **App settings → Secrets** only if you intend to run ingestion in the hosted environment; do not put secrets in GitHub.

## Repeatable local sync

Use the SQLite database as the durable local store and the CSV as the dashboard interchange file. The database and downloaded data are excluded from Git by `.gitignore`. To inspect the stored snapshot or sync log, import `load_jobs` and `sync_history` from `storage.py`. The current sync command performs a bounded current-jobs refresh; the separate changes-feed command supports incremental updates.

## Incremental updates and expired adverts

After the initial load, start the changes feed using the watermark automatically captured by `sync_jobs.py` immediately before the first backfill. Example:

```bash
python sync_changes.py
```

**Important usage/cost note:** the provider's changes endpoint is a global feed and its documented filters do not include country. Each event returned counts toward API usage, even though this project only stores events explicitly identified as Kenya jobs. Start with the conservative one-page default, review your provider usage, and do not schedule frequent polling until you have confirmed the allowance and cost. See the [changes endpoint documentation](https://headcountlabs.com/docs/jobs/) and [ingestion strategy](https://headcountlabs.com/docs/ingestion-strategy/).

The first `sync_jobs.py` run records `jobs_changes_since` in SQLite before loading the initial snapshot. The first changes-feed run uses that saved watermark; subsequent runs resume from the provider's opaque cursor automatically. Each page's events and cursor checkpoint are committed together. Event IDs are deduplicated, created/updated jobs are upserted, and expired jobs are retained with `is_active=False`. The dashboard hides expired records by default and lets you include them for historical analysis. Run the changes feed only after the initial backfill has completed.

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
See `sql/schema.sql`. The main table stores job advert metadata, source attribution and optional source-published pay fields; `job_skills` stores one extracted skill per advert. Multiple pay bands are retained as JSON rather than collapsed into a misleading single range.

## Limitations and next steps
- Keyword extraction and role-family rules are explainable baselines; they cannot reliably understand context, synonyms or negation.
- The candidate skills-gap analyser is a self-assessment against the selected advert sample; it does not verify proficiency or predict hiring outcomes.
- Job advert counts are not equivalent to unique vacancies or total employment.
- The synthetic sample contains no salary data. Salary analytics only display pay explicitly published in a source record; currencies and intervals remain separate, and missing pay is never imputed.
- Next iteration: calibrated NLP extraction, source registry, richer occupation taxonomy and skill-demand comparisons across trusted data sources.

## Stack
Python, pandas, NumPy, SQL, Streamlit, Plotly, pytest.
