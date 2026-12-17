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
- Automated tests for data quality and core analytics.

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
- Next iteration: source registry, permitted API/CSV ingestion, deduplication, occupation taxonomy, skill co-occurrence and time-series comparisons.

## Stack
Python, pandas, NumPy, SQL, Streamlit, Plotly, pytest.
