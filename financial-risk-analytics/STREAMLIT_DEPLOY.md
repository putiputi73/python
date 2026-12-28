# Run this Streamlit app

## Run locally
```bash
cd financial-risk-analytics
python -m venv .venv
# Activate the environment
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Sign in to Streamlit Community Cloud with GitHub.
2. Select **New app** and choose repository `putiputi73/python`.
3. Set branch to `main`.
4. Set **Main file path** to `financial-risk-analytics/app.py`.
5. Deploy. Streamlit installs packages from `financial-risk-analytics/requirements.txt`.

The app starts with synthetic demonstration data. Upload your own CSV to analyze real price history. The CSV must contain one date column and at least one positive numeric price column.
