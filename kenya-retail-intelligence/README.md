# Kenya Retail Intelligence Dashboard

[![Live app](https://img.shields.io/badge/Live%20dashboard-Open%20app-ff4b4b?logo=streamlit&logoColor=white)](https://python-dpvgtqjbycxyjipxcqcldu.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/App-Streamlit-ff4b4b?logo=streamlit&logoColor=white)](https://streamlit.io/)

An interactive business-intelligence dashboard for exploring sales, gross profit, product performance, branch performance and payment patterns in a simulated Kenyan retail business.

**[Launch the live dashboard](https://python-dpvgtqjbycxyjipxcqcldu.streamlit.app/)** · **[Read the case study](CASE_STUDY.md)** · **[View source code](https://github.com/putiputi73/python/tree/main/kenya-retail-intelligence)**

> **Data transparency:** This project uses reproducible synthetic data. It does not represent actual sales, customers, branches or market statistics from any Kenyan retailer. All currency values are illustrative KSh amounts.

## Dashboard preview

![Kenya Retail Intelligence live dashboard](images/dashboard-overview.webp)

*Screenshot captured from the deployed Streamlit application. Values shown are generated sample data, not actual retailer results.*

## The business problem

Retail managers need a clear view of what is selling, where revenue is generated, whether sales are profitable, and how customer payment behaviour varies. Raw transaction records are not enough: they must be validated, transformed into useful metrics and presented in a form that supports decisions.

This project demonstrates that end-to-end workflow using Python.

## What the dashboard provides

- KPI cards for revenue, gross profit, gross margin and units sold.
- Monthly revenue and gross-profit trend analysis.
- Revenue breakdown by product category.
- Branch-level revenue and profit comparison.
- Payment-method mix.
- Top products ranked by gross profit.
- Interactive filters for date range, branch, category and payment method.
- CSV export of the filtered transaction data.
- Basic data-quality checks for missing values, duplicate transaction IDs and date coverage.

## Technical approach

| Layer | Implementation |
|---|---|
| Data generation | NumPy with a fixed random seed |
| Data transformation | Pandas |
| Metrics | Revenue, cost of goods sold, gross profit and gross margin |
| Visualisation | Plotly |
| User interface | Streamlit |
| Automated checks | Pytest |
| Deployment | Streamlit Community Cloud |
| Version control | Git and GitHub |

## Run locally

Python 3.11 or newer is recommended.

```bash
git clone https://github.com/putiputi73/python.git
cd python/kenya-retail-intelligence
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
python generate_data.py
streamlit run app.py
```

The app can also generate the sample data in memory when the CSV file is absent.

## Project structure

```text
kenya-retail-intelligence/
├── app.py
├── generate_data.py
├── requirements.txt
├── CASE_STUDY.md
└── tests/
    └── test_metrics.py
```

## Key metric definitions

- **Revenue:** sum of selling price multiplied by units sold.
- **Cost of goods sold (COGS):** sum of unit cost multiplied by units sold.
- **Gross profit:** revenue less COGS.
- **Gross margin:** gross profit divided by revenue.

These are gross-profit measures; they do not include rent, salaries, tax, financing costs or other operating expenses.

## Quality and reproducibility

The generator uses a fixed seed so the same parameters reproduce the same dataset. The test suite checks core metrics, schema expectations, unique transaction identifiers and invalid row-count handling.

Run tests from this directory:

```bash
pytest -q
```

GitHub Actions is configured to run the tests on relevant pushes and pull requests. Check the repository's Actions tab for the latest execution status.

## Limitations and next steps

This is a portfolio demonstration, not a production retail system. The generated dataset does not include returns, discounts, inventory movements, supplier lead times, taxes or operating expenses. A real deployment would require permissioned business data, role-based access, stronger data governance, monitoring and reconciliation against source systems.

Potential extensions include inventory stock-out analysis, customer cohort analysis, demand forecasting and branch-level profitability after operating costs.
