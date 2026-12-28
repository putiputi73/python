import pandas as pd
import pytest

from data_quality import validate_job_postings


def sample_jobs():
    return pd.DataFrame({
        "job_id": ["KE-001", "KE-002"],
        "posted_date": ["2026-01-02", "2026-01-03"],
        "job_title": ["Data Analyst", "Accountant"],
        "sector": ["Technology", "Finance"],
        "location": ["Nairobi", "Mombasa"],
        "experience_level": ["Mid", "Entry"],
        "employment_type": ["Permanent", "Contract"],
        "education": ["Bachelor's", "Diploma"],
        "description": ["Python and SQL", "Accounting"],
        "source": ["Example", "Example"],
        "is_synthetic": [False, False],
    })


def test_clean_dataset_has_no_issues():
    result = validate_job_postings(sample_jobs())
    assert result["rows"] == 2
    assert result["duplicate_job_ids"] == 0
    assert result["invalid_posted_dates"] == 0
    assert result["missing_required_values"] == 0
    assert result["issues"] == []


def test_duplicate_ids_and_invalid_dates_are_reported():
    df = sample_jobs()
    df.loc[1, "job_id"] = "KE-001"
    df.loc[1, "posted_date"] = "not-a-date"
    result = validate_job_postings(df)
    assert result["duplicate_job_ids"] == 2
    assert result["invalid_posted_dates"] == 1
    assert len(result["issues"]) == 2


def test_missing_required_column_raises_clear_error():
    with pytest.raises(ValueError, match="Missing required columns"):
        validate_job_postings(sample_jobs().drop(columns=["sector"]))


def test_reversed_published_pay_range_is_reported():
    df = sample_jobs()
    df["pay_min"] = [90000, 50000]
    df["pay_max"] = [60000, 70000]
    df["pay_currency"] = ["KES", "KES"]
    df["pay_interval"] = ["month", "month"]
    result = validate_job_postings(df)
    assert result["invalid_salary_records"] == 1
