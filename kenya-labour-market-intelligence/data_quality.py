"""Transparent quality checks for labour-market job-advert datasets."""
from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = (
    "job_id", "posted_date", "job_title", "sector", "location",
    "experience_level", "employment_type", "education", "description",
    "source", "is_synthetic",
)


def validate_job_postings(df: pd.DataFrame) -> dict:
    """Return reproducible quality counts and human-readable warnings.

    The function does not modify the input dataframe or silently repair records.
    Missing optional pay fields are not treated as errors because many adverts
    do not publish compensation.
    """
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")

    rows = len(df)
    duplicate_ids = int(df["job_id"].astype("string").duplicated(keep=False).sum())
    blank_required = 0
    for column in REQUIRED_COLUMNS:
        values = df[column]
        blank_required += int(values.isna().sum())
        if pd.api.types.is_string_dtype(values) or values.dtype == object:
            blank_required += int(values.astype("string").str.strip().eq("").fillna(False).sum())

    parsed_dates = pd.to_datetime(df["posted_date"], errors="coerce")
    invalid_dates = int(parsed_dates.isna().sum())
    synthetic = df["is_synthetic"].astype("string").str.lower().isin(["true", "1", "yes"]).sum()

    invalid_pay = 0
    pay_columns = {"pay_min", "pay_max", "pay_currency", "pay_interval"}
    if pay_columns.issubset(df.columns):
        low = pd.to_numeric(df["pay_min"], errors="coerce")
        high = pd.to_numeric(df["pay_max"], errors="coerce")
        has_pay = low.notna() | high.notna()
        invalid_pay = int((has_pay & ((low < 0) | (high < 0) | (low.notna() & high.notna() & (low > high)))).sum())

    issues = []
    if duplicate_ids:
        issues.append(f"{duplicate_ids:,} rows have job IDs that appear more than once.")
    if invalid_dates:
        issues.append(f"{invalid_dates:,} rows have missing or unparseable posting dates.")
    if blank_required:
        issues.append(f"{blank_required:,} required-field values are blank or missing.")
    if invalid_pay:
        issues.append(f"{invalid_pay:,} rows contain negative or reversed published pay ranges.")

    return {
        "rows": rows,
        "duplicate_job_ids": duplicate_ids,
        "invalid_posted_dates": invalid_dates,
        "missing_required_values": blank_required,
        "synthetic_records": int(synthetic),
        "invalid_salary_records": invalid_pay,
        "issues": issues,
    }
