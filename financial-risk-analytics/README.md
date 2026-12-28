# Portfolio Risk & Performance Lab

A Python/Streamlit quantitative analytics workspace for exploring portfolio returns, historical risk and simulated future scenarios.

## Features
- Price validation and simple/log return calculations.
- Portfolio aggregation with normalized user-entered weights.
- Annualized return and volatility, Sharpe ratio, historical VaR/CVaR and maximum drawdown.
- **Monte Carlo simulation using historical bootstrap resampling**, with configurable horizon, simulation count and starting value.
- Terminal-value percentiles, probability of loss, simulated path chart and CSV exports.
- Asset correlation matrix, return distribution and portfolio growth visualization.

## Run locally
```bash
cd financial-risk-analytics
python -m venv .venv
# Activate the environment, then:
pip install -r requirements.txt
python generate_data.py
streamlit run app.py
```

## Input data
Upload a CSV with one date column and one or more positive numeric price columns. Choose the date column in the app. The generated sample dataset is synthetic and is only for demonstrating the analytics.

## Tests
```bash
pytest -q
```

## Monte Carlo methodology
The simulator resamples observed daily portfolio returns with replacement. Each simulated path compounds those sampled returns from the selected starting value. Resampling historical portfolio returns preserves the observed empirical distribution (including skew and fat tails) better than imposing a normal distribution, but it assumes sampled days are independent and identically distributed. It does not model volatility clustering, regime changes, liquidity constraints or structural breaks. Results are scenario analysis, not predictions.

## Existing risk methodology
- Daily returns are simple percentage returns or log returns.
- Annualization uses 252 trading periods.
- Historical VaR is the negative empirical return quantile at the selected confidence level.
- Historical CVaR is the negative mean return in the empirical tail beyond that quantile.
- Maximum drawdown is the minimum peak-to-trough decline in the cumulative wealth index.
- Sharpe ratio uses a zero risk-free rate assumption.

## Limitations
This is an educational analytics tool, not a trading system, price forecast or investment recommendation. Historical risk estimates are sensitive to sample period and data quality.
