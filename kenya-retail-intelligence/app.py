"""Interactive retail performance dashboard."""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from generate_data import generate_transactions

st.set_page_config(page_title="Kenya Retail Intelligence", page_icon="📊", layout="wide")
st.title("🇰🇪 Kenya Retail Intelligence")
st.caption("A synthetic multi-branch retail dataset | Decision support dashboard")

DATA_PATH = Path(__file__).parent / "data" / "retail_transactions.csv"

@st.cache_data
def load_data() -> pd.DataFrame:
    if DATA_PATH.exists():
        df = pd.read_csv(DATA_PATH, parse_dates=["date"])
    else:
        df = generate_transactions()
    required = {"date", "branch", "county", "category", "product", "units",
                "revenue_kes", "cost_kes", "gross_profit_kes", "payment_method",
                "customer_segment"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing columns: {sorted(missing)}")
    return df

df = load_data()
with st.sidebar:
    st.header("Filters")
    min_date, max_date = df["date"].min().date(), df["date"].max().date()
    date_range = st.date_input("Transaction period", value=(min_date, max_date),
                               min_value=min_date, max_value=max_date)
    branches = st.multiselect("Branch", sorted(df["branch"].unique()), default=sorted(df["branch"].unique()))
    categories = st.multiselect("Category", sorted(df["category"].unique()), default=sorted(df["category"].unique()))
    payments = st.multiselect("Payment method", sorted(df["payment_method"].unique()), default=sorted(df["payment_method"].unique()))

if len(date_range) == 2:
    start_date, end_date = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
else:
    start_date, end_date = pd.Timestamp(min_date), pd.Timestamp(max_date)

filtered = df[
    df["date"].between(start_date, end_date)
    & df["branch"].isin(branches)
    & df["category"].isin(categories)
    & df["payment_method"].isin(payments)
].copy()

if filtered.empty:
    st.warning("No transactions match the selected filters.")
    st.stop()

revenue = filtered["revenue_kes"].sum()
cost = filtered["cost_kes"].sum()
profit = filtered["gross_profit_kes"].sum()
margin = profit / revenue if revenue else 0
c1, c2, c3, c4 = st.columns(4)
c1.metric("Revenue", f"KSh {revenue:,.0f}")
c2.metric("Gross profit", f"KSh {profit:,.0f}")
c3.metric("Gross margin", f"{margin:.1%}")
c4.metric("Units sold", f"{filtered['units'].sum():,}")

monthly = (filtered.assign(month=filtered["date"].dt.to_period("M").dt.to_timestamp())
           .groupby("month", as_index=False)
           .agg(revenue_kes=("revenue_kes", "sum"), gross_profit_kes=("gross_profit_kes", "sum")))
left, right = st.columns(2)
with left:
    st.subheader("Monthly revenue trend")
    st.plotly_chart(px.line(monthly, x="month", y="revenue_kes", markers=True,
                            labels={"month": "Month", "revenue_kes": "Revenue (KSh)"}),
                    use_container_width=True)
with right:
    st.subheader("Revenue by category")
    by_category = filtered.groupby("category", as_index=False)["revenue_kes"].sum().sort_values("revenue_kes", ascending=False)
    st.plotly_chart(px.bar(by_category, x="category", y="revenue_kes", color="category",
                           labels={"category": "Category", "revenue_kes": "Revenue (KSh)"}),
                    use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Branch performance")
    branch_perf = filtered.groupby("branch", as_index=False).agg(
        revenue_kes=("revenue_kes", "sum"), gross_profit_kes=("gross_profit_kes", "sum"))
    branch_perf = branch_perf.sort_values("revenue_kes", ascending=False)
    st.plotly_chart(px.bar(branch_perf, x="branch", y="revenue_kes",
                           labels={"branch": "Branch", "revenue_kes": "Revenue (KSh)"}),
                    use_container_width=True)
with right:
    st.subheader("Payment mix")
    payment_mix = filtered.groupby("payment_method", as_index=False)["revenue_kes"].sum()
    st.plotly_chart(px.pie(payment_mix, names="payment_method", values="revenue_kes", hole=.45),
                    use_container_width=True)

st.subheader("Top products by gross profit")
product_perf = filtered.groupby(["product", "category"], as_index=False).agg(
    units_sold=("units", "sum"), revenue_kes=("revenue_kes", "sum"),
    gross_profit_kes=("gross_profit_kes", "sum"))
st.dataframe(product_perf.sort_values("gross_profit_kes", ascending=False).head(10),
             use_container_width=True, hide_index=True)

st.download_button("Download filtered transactions (CSV)",
                   filtered.to_csv(index=False).encode("utf-8"),
                   file_name="filtered_retail_transactions.csv", mime="text/csv")
with st.expander("Data quality checks"):
    st.write(f"Rows displayed: {len(filtered):,}")
    st.write(f"Missing values: {int(filtered.isna().sum().sum())}")
    st.write(f"Duplicate transaction IDs: {int(filtered['transaction_id'].duplicated().sum())}")
    st.write(f"Date coverage: {filtered['date'].min().date()} to {filtered['date'].max().date()}")
