# Kenya Retail Intelligence Dashboard

A portfolio-grade Python analytics project that simulates a multi-branch Kenyan retailer and turns transactional data into decision-ready business intelligence.

## Business questions
- Which branches, product categories and products drive revenue and gross profit?
- How do sales and margins change over time?
- Which payment methods do customers use?
- What are the top-performing counties and branches?
- Which products may need management attention?

## Stack
Python · Pandas · NumPy · Streamlit · Plotly · Pytest

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python generate_data.py
streamlit run app.py
```

The generator creates a reproducible synthetic dataset in `data/retail_transactions.csv`. No real customer or business data is used.

## Project structure
```
kenya-retail-intelligence/
├── app.py
├── generate_data.py
├── requirements.txt
├── data/                 # generated locally
└── tests/
    └── test_metrics.py
```

## Key metrics
- **Revenue:** sum of selling price multiplied by units sold.
- **Cost of goods sold:** sum of unit cost multiplied by units sold.
- **Gross profit:** revenue less cost of goods sold.
- **Gross margin:** gross profit divided by revenue.

## Data model
Each row represents a product line in a retail transaction. Fields include transaction date, transaction ID, branch, county, product category, product, units sold, unit selling price, unit cost, payment method and customer segment.

## Deploy the dashboard

1. Open [Streamlit Community Cloud](https://share.streamlit.io/) and sign in with GitHub.
2. Select **Create app** and choose this repository.
3. Set branch to `main` and app file path to `kenya-retail-intelligence/app.py`.
4. Deploy. Streamlit installs dependencies from this project's `requirements.txt`.

The dashboard generates sample data automatically if the CSV file is absent. All data is synthetic.

## Continuous integration

GitHub Actions runs the automated test suite for relevant pushes and pull requests. Check the repository's **Actions** tab for the run status.

## Notes
This is a synthetic-data demonstration project designed to showcase data generation, data validation, transformation, KPI engineering, exploratory analysis and dashboard development. Findings should not be interpreted as actual Kenyan retail market statistics.
