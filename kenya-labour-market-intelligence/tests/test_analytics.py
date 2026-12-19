import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_data import generate
from analytics import (
    add_skill_columns, classify_role, extract_skills, monthly_skill_demand,
    role_family_frequency, skill_cooccurrence, skill_frequency, validate_jobs,
)


def test_generator_is_reproducible():
    pd.testing.assert_frame_equal(generate(20, 7), generate(20, 7))


def test_generated_job_ids_are_unique():
    df = generate(100)
    assert df.job_id.is_unique
    assert len(df) == 100


def test_skill_extraction():
    assert set(extract_skills("Python, SQL, Power BI and Excel")) == {"Python", "SQL", "Power BI", "Excel"}


def test_skill_frequency_counts_unique_postings_and_share():
    df = generate(30)
    freq = skill_frequency(df)
    assert {"skill", "job_postings", "posting_share_pct"} <= set(freq.columns)
    assert (freq.job_postings > 0).all()
    assert (freq.posting_share_pct <= 100).all()


def test_missing_columns_rejected():
    with pytest.raises(ValueError):
        validate_jobs(pd.DataFrame({"job_id": ["1"]}))


def test_empty_description_rejected():
    df = generate(2)
    df.loc[0, "description"] = ""
    with pytest.raises(ValueError):
        add_skill_columns(df)


def test_role_classification():
    assert classify_role("Senior Data Analyst") == "Data & Analytics"
    assert classify_role("Accounts Assistant") == "Finance & Accounting"


def test_skill_cooccurrence_counts_each_pair_once_per_job():
    df = generate(3)
    df["job_title"] = "Data Analyst"
    df["description"] = "Python SQL Python"
    pairs = skill_cooccurrence(df, min_pair_count=1)
    assert len(pairs) == 1
    assert pairs.iloc[0]["job_postings"] == 3


def test_monthly_skill_demand_and_role_family():
    df = generate(10)
    trend = monthly_skill_demand(df)
    roles = role_family_frequency(df)
    assert {"month", "skill", "job_postings"} <= set(trend.columns)
    assert {"role_family", "job_postings"} <= set(roles.columns)
