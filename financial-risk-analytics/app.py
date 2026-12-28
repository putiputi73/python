from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
from analytics import calculate_returns, correlation_matrix, portfolio_returns, risk_metrics
from generate_data import generate_prices
from monte_carlo import monte_carlo_simulation

st.set_page_config(
    page_title="Portfolio Risk Lab",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .block-container {padding-top: 1.8rem; padding-bottom: 2.5rem;}
    [data-testid="stMetric"] {background: rgba(128,128,128,.08); border: 1px solid rgba(128,128,128,.18); padding: 14px 16px; border-radius: 12px;}
    div[data-testid="stMetricValue"] {font-size: 1.55rem;}
    .hero {padding: 1.25rem 1.5rem; border: 1px solid rgba(128,128,128,.25); border-radius: 16px; margin-bottom: 1rem;}
    .muted {opacity: .72; font-size: .9rem;}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>📈 Portfolio Risk & Performance Lab</h1><p class="muted">A personal workspace for portfolio construction, performance measurement and downside-risk analysis.</p></div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("Data & settings")
    source = st.radio("Data source", ["Illustrative sample", "Upload my prices"], index=0)
    confidence = st.select_slider("VaR confidence", options=[0.90, 0.95, 0.975, 0.99], value=0.95)
    return_method = st.radio("Return method", ["simple", "log"], horizontal=True)
    st.divider()
    st.caption("Annualization assumes 252 trading days. Risk estimates are historical, not forecasts.")

if source == "Upload my prices":
    uploaded = st.file_uploader("Upload CSV", type=["csv"], help="Include one date column and one positive price column per asset.")
    if uploaded is None:
        st.info("Upload a price CSV to start. You can use the sample mode while preparing your file.")
        st.stop()
    try:
        raw = pd.read_csv(uploaded)
        if raw.empty or len(raw.columns) < 2:
            st.error("The CSV needs a date column and at least one asset price column.")
            st.stop()
        date_col = st.selectbox("Which column contains dates?", raw.columns)
        prices = raw.set_index(date_col)
    except Exception as exc:
        st.error(f"Unable to read CSV: {exc}")
        st.stop()
else:
    prices = generate_prices()
    st.caption("Using generated synthetic data for demonstration. It is not live market data.")

try:
    returns = calculate_returns(prices, return_method)
    if returns.empty or returns.shape[1] == 0:
        st.error("Not enough valid price observations to calculate returns.")
        st.stop()
except Exception as exc:
    st.error(f"Data validation failed: {exc}")
    st.stop()

st.subheader("Portfolio construction")
st.caption("Set a percentage allocation for each asset. The app normalizes entered weights to 100% for calculations.")
weights = {}
asset_cols = st.columns(min(4, len(returns.columns)))
for i, asset in enumerate(returns.columns):
    with asset_cols[i % len(asset_cols)]:
        weights[asset] = st.number_input(
            asset.replace("_", " "),
            min_value=0.0,
            max_value=100.0,
            value=round(100.0 / len(returns.columns), 2),
            step=1.0,
            key=f"weight_{asset}",
        )

if sum(weights.values()) <= 0:
    st.warning("Allocate a positive weight to at least one asset.")
    st.stop()

try:
    port = portfolio_returns(returns, weights)
    metrics = risk_metrics(port, confidence)
except Exception as exc:
    st.error(f"Portfolio calculation failed: {exc}")
    st.stop()

st.caption(f"Entered allocation: {sum(weights.values()):.1f}% · Normalized allocation: 100%")
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Annualized return", f"{metrics['annualized_return']:.2%}")
k2.metric("Annualized volatility", f"{metrics['annualized_volatility']:.2%}")
k3.metric("Sharpe ratio", f"{metrics['sharpe_ratio']:.2f}")
k4.metric(f"{confidence:.1%} VaR", f"{metrics['historical_var']:.2%}")
k5.metric("Maximum drawdown", f"{metrics['maximum_drawdown']:.2%}")

tab_overview, tab_risk, tab_monte, tab_assets, tab_data = st.tabs(
    ["📊 Performance", "⚠️ Risk analysis", "🎲 Monte Carlo", "🧩 Asset analysis", "📁 Data"]
)

with tab_overview:
    wealth = (1 + port).cumprod()
    fig = px.line(
        x=wealth.index, y=wealth.values,
        labels={"x": "Date", "y": "Growth of 1 unit"},
        title="Cumulative portfolio growth",
    )
    fig.update_layout(margin=dict(l=10, r=10, t=55, b=10), hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("**Portfolio summary**")
    st.write(
        f"Calculated from **{metrics['observations']:,}** return observations. "
        f"The annualized return is **{metrics['annualized_return']:.2%}**, "
        f"with annualized volatility of **{metrics['annualized_volatility']:.2%}**."
    )

with tab_risk:
    wealth = (1 + port).cumprod()
    drawdown = wealth / wealth.cummax() - 1
    fig_dd = px.area(
        x=drawdown.index, y=drawdown.values * 100,
        labels={"x": "Date", "y": "Drawdown (%)"},
        title="Portfolio drawdown from previous peak",
    )
    fig_dd.update_layout(margin=dict(l=10, r=10, t=55, b=10))
    st.plotly_chart(fig_dd, use_container_width=True)
    fig_hist = px.histogram(
        port * 100, nbins=45,
        labels={"value": "Daily return (%)"},
        title="Distribution of daily portfolio returns",
    )
    fig_hist.add_vline(x=-metrics["historical_var"] * 100, line_dash="dash", annotation_text=f"VaR {confidence:.1%}")
    st.plotly_chart(fig_hist, use_container_width=True)
    r1, r2, r3 = st.columns(3)
    r1.metric("Historical CVaR", f"{metrics['historical_cvar']:.2%}")
    r2.metric("Worst daily return", f"{port.min():.2%}")
    r3.metric("Best daily return", f"{port.max():.2%}")

with tab_monte:
    st.subheader("Monte Carlo portfolio simulator")
    st.caption("Historical bootstrap: each simulated day randomly samples one observed portfolio return. This preserves the observed daily return distribution without assuming normally distributed returns.")
    c1, c2, c3 = st.columns(3)
    with c1:
        horizon = st.selectbox("Forecast horizon", [21, 63, 126, 252], index=3, format_func=lambda x: f"{x} trading days")
    with c2:
        n_sims = st.select_slider("Number of simulations", options=[1000, 2500, 5000, 10000, 25000], value=10000)
    with c3:
        initial_value = st.number_input("Starting portfolio value", min_value=100.0, value=10000.0, step=1000.0)
    seed = st.number_input("Random seed (reproducibility)", min_value=0, max_value=2_147_483_647, value=42, step=1)
    try:
        # Monte Carlo compounds simple returns even when the main dashboard displays log returns.
        simulation_returns = portfolio_returns(calculate_returns(prices, "simple"), weights)
        paths, mc = monte_carlo_simulation(
            simulation_returns, horizon_days=horizon, simulations=n_sims,
            initial_value=initial_value, seed=int(seed),
        )
        terminal = paths.iloc[:, -1]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Median terminal value", f"{mc['median_terminal_value']:,.2f}")
        m2.metric("Mean terminal value", f"{mc['mean_terminal_value']:,.2f}")
        m3.metric("Probability of loss", f"{mc['probability_of_loss']:.1%}")
        m4.metric("5th percentile value", f"{mc['p05_terminal_value']:,.2f}")

        # Display a representative subset of paths to keep the chart responsive.
        display_paths = paths.iloc[:min(150, len(paths))]
        fan = go.Figure()
        x_axis = list(range(horizon + 1))
        for row in display_paths.itertuples(index=False, name=None):
            fan.add_trace(go.Scatter(x=x_axis, y=row, mode="lines", line=dict(width=0.6), opacity=0.12, showlegend=False, hoverinfo="skip"))
        fan.add_trace(go.Scatter(x=x_axis, y=paths.median(axis=0), mode="lines", name="Median path", line=dict(width=3)))
        fan.update_layout(title="Simulated portfolio paths (up to 150 shown)", xaxis_title="Trading day", yaxis_title="Portfolio value", margin=dict(l=10, r=10, t=55, b=10))
        st.plotly_chart(fan, use_container_width=True)

        dist = px.histogram(terminal, nbins=55, title="Distribution of terminal portfolio values", labels={"value": "Terminal value"})
        dist.add_vline(x=initial_value, line_dash="dash", annotation_text="Starting value")
        st.plotly_chart(dist, use_container_width=True)

        summary = pd.DataFrame({
            "Statistic": ["5th percentile", "25th percentile", "Median", "75th percentile", "95th percentile", "Mean", "Probability of loss"],
            "Value": [mc["p05_terminal_value"], mc["p25_terminal_value"], mc["median_terminal_value"], mc["p75_terminal_value"], mc["p95_terminal_value"], mc["mean_terminal_value"], mc["probability_of_loss"]],
        })
        st.dataframe(summary, hide_index=True, use_container_width=True)
        st.download_button("⬇ Download all simulated paths", paths.to_csv(index=False).encode("utf-8"), "monte_carlo_paths.csv", "text/csv")
        st.download_button("⬇ Download terminal outcomes", terminal.rename("terminal_value").to_csv(index=False).encode("utf-8"), "monte_carlo_terminal_values.csv", "text/csv")
    except Exception as exc:
        st.error(f"Monte Carlo simulation failed: {exc}")

with tab_assets:
    left, right = st.columns(2)
    with left:
        allocation = pd.DataFrame({"Asset": list(weights), "Entered weight (%)": list(weights.values())})
        allocation = allocation[allocation["Entered weight (%)"] > 0]
        fig_alloc = px.pie(allocation, names="Asset", values="Entered weight (%)", hole=0.48, title="Entered portfolio allocation")
        st.plotly_chart(fig_alloc, use_container_width=True)
    with right:
        corr = correlation_matrix(returns)
        fig_corr = px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale="RdBu", title="Asset return correlation")
        st.plotly_chart(fig_corr, use_container_width=True)
    st.markdown("**Individual asset performance**")
    asset_stats = pd.DataFrame({
        "Asset": returns.columns,
        "Mean daily return": returns.mean().values,
        "Daily volatility": returns.std().values,
        "Observations": returns.count().values,
    })
    st.dataframe(asset_stats, hide_index=True, use_container_width=True)

with tab_data:
    detail = pd.DataFrame({
        "Metric": ["Observations", "Annualized return", "Annualized volatility", "Sharpe ratio (zero risk-free rate)", f"Historical VaR ({confidence:.1%})", f"Historical CVaR ({confidence:.1%})", "Maximum drawdown"],
        "Value": [metrics["observations"], metrics["annualized_return"], metrics["annualized_volatility"], metrics["sharpe_ratio"], metrics["historical_var"], metrics["historical_cvar"], metrics["maximum_drawdown"]],
    })
    st.dataframe(detail, hide_index=True, use_container_width=True)
    st.download_button(
        "⬇ Download portfolio returns",
        port.rename("portfolio_return").to_csv().encode("utf-8"),
        "portfolio_returns.csv",
        "text/csv",
        use_container_width=True,
    )
    st.download_button(
        "⬇ Download asset returns",
        returns.to_csv().encode("utf-8"),
        "asset_returns.csv",
        "text/csv",
        use_container_width=True,
    )
    st.caption(f"Price history: {prices.index.min()} to {prices.index.max()} · Assets: {len(returns.columns)}")

st.divider()
st.caption("Portfolio Risk Lab · Educational analytics only. Historical returns do not guarantee future performance. Monte Carlo outcomes are scenarios, not forecasts or guarantees.")
