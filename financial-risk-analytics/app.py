from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
from analytics import calculate_returns, correlation_matrix, portfolio_returns, risk_metrics
from generate_data import generate_prices

st.set_page_config(page_title="Portfolio Risk Lab", page_icon="📊", layout="wide")
st.title("Portfolio Risk & Performance Lab")
st.caption("A personal quantitative analytics workspace. Illustrative data is synthetic, not market data.")

with st.sidebar:
    st.header("Analysis settings")
    confidence = st.select_slider("VaR confidence level", options=[0.90, 0.95, 0.975, 0.99], value=0.95)
    return_method = st.radio("Return calculation", ["simple", "log"], horizontal=True)
    st.caption("Historical VaR/CVaR are sample-based estimates, not forecasts.")

uploaded = st.file_uploader("Upload a price CSV (date column + one column per asset)", type="csv")
if uploaded:
    raw = pd.read_csv(uploaded)
    date_col = st.selectbox("Select date column", raw.columns)
    prices = raw.set_index(date_col)
else:
    prices = generate_prices()

try:
    returns = calculate_returns(prices, return_method)
    if returns.empty or returns.shape[1] == 0:
        st.warning("Not enough valid price observations to calculate returns.")
        st.stop()
except Exception as exc:
    st.error(f"Could not process this dataset: {exc}")
    st.stop()

st.subheader("Portfolio allocation")
weights = {}
cols = st.columns(min(4, len(returns.columns)))
for i, asset in enumerate(returns.columns):
    with cols[i % len(cols)]:
        weights[asset] = st.number_input(f"{asset} weight (%)", min_value=0.0, max_value=100.0, value=100.0/len(returns.columns), step=1.0)
total = sum(weights.values())
st.caption(f"Entered allocation: {total:.1f}% — weights are normalized automatically.")
try:
    port = portfolio_returns(returns, weights)
    metrics = risk_metrics(port, confidence)
except Exception as exc:
    st.error(str(exc))
    st.stop()

a, b, c, d, e = st.columns(5)
a.metric("Annualized return", f"{metrics['annualized_return']:.2%}")
b.metric("Annualized volatility", f"{metrics['annualized_volatility']:.2%}")
c.metric("Sharpe ratio", f"{metrics['sharpe_ratio']:.2f}")
d.metric(f"{confidence:.1%} historical VaR", f"{metrics['historical_var']:.2%}")
e.metric("Maximum drawdown", f"{metrics['maximum_drawdown']:.2%}")

wealth = (1 + port).cumprod().rename("Portfolio growth")
st.subheader("Growth of one unit invested")
st.line_chart(wealth)

left, right = st.columns(2)
with left:
    st.subheader("Asset return correlation")
    st.plotly_chart(px.imshow(correlation_matrix(returns), text_auto=".2f", zmin=-1, zmax=1, aspect="auto"), use_container_width=True)
with right:
    st.subheader("Return distribution")
    st.plotly_chart(px.histogram(port, nbins=50, labels={"value": "Daily return"}, title="Daily portfolio returns"), use_container_width=True)

st.subheader("Risk detail")
detail = pd.DataFrame({
    "Metric": ["Observations", "Annualized return", "Annualized volatility", "Sharpe ratio", "Historical VaR", "Historical CVaR", "Maximum drawdown"],
    "Value": [metrics["observations"], metrics["annualized_return"], metrics["annualized_volatility"], metrics["sharpe_ratio"], metrics["historical_var"], metrics["historical_cvar"], metrics["maximum_drawdown"]],
})
st.dataframe(detail, hide_index=True, use_container_width=True)
st.download_button("Download portfolio returns", port.rename("portfolio_return").to_csv().encode(), "portfolio_returns.csv", "text/csv")
st.info("Educational analytics only. Synthetic sample data is not evidence of actual asset performance and this tool does not provide investment advice.")
