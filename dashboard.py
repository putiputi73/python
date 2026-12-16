"""Local Streamlit dashboard for the SQLite catalogue output."""
from pathlib import Path
import sqlite3

import pandas as pd
import streamlit as st

DB_PATH = Path("data/books.sqlite")

st.set_page_config(page_title="Catalogue Analytics", page_icon="📚", layout="wide")
st.title("Books Catalogue Analytics")
st.caption("A lightweight analytics layer for the Enterprise Web Data Pipeline.")

if not DB_PATH.exists():
    st.info("No local database yet. Run `python -m src.pipeline --max-pages 3` first.")
    st.stop()

with sqlite3.connect(DB_PATH) as connection:
    data = pd.read_sql_query(
        "SELECT title, price, availability, rating, product_url, source_page, extracted_at FROM books",
        connection,
    )

if data.empty:
    st.warning("The database exists but contains no extracted records.")
    st.stop()

data["price"] = pd.to_numeric(data["price"], errors="coerce")
data["rating"] = pd.to_numeric(data["rating"], errors="coerce")
data = data.dropna(subset=["price", "rating"])

col1, col2, col3, col4 = st.columns(4)
col1.metric("Books extracted", f"{len(data):,}")
col2.metric("Average price", f"£{data['price'].mean():.2f}")
col3.metric("Average rating", f"{data['rating'].mean():.2f} / 5")
col4.metric("Unique pages", f"{data['source_page'].nunique():,}")

left, right = st.columns(2)
with left:
    st.subheader("Price distribution")
    st.bar_chart(data["price"].value_counts(bins=12, sort=False).sort_index())
with right:
    st.subheader("Books by rating")
    rating_counts = data["rating"].value_counts().sort_index()
    st.bar_chart(rating_counts)

st.subheader("Availability")
st.bar_chart(data["availability"].value_counts())

st.subheader("Extracted records")
search = st.text_input("Search titles")
filtered = data[data["title"].str.contains(search, case=False, na=False)] if search else data
st.dataframe(filtered, use_container_width=True, hide_index=True)
st.download_button(
    "Download filtered data as CSV",
    filtered.to_csv(index=False).encode("utf-8"),
    file_name="books_catalogue.csv",
    mime="text/csv",
)
