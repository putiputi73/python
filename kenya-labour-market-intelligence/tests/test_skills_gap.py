import pandas as pd
import pytest

from skills_gap import build_skills_gap, skills_gap_summary


def sample_jobs():
    return pd.DataFrame({
        "job_id": ["1", "2", "3"],
        "skills": [["Python", "SQL"], ["SQL", "Excel"], ["Python"]],
    })


def test_market_demand_counts_unique_adverts():
    gap = build_skills_gap(sample_jobs(), ["Python"])
    sql = gap.loc[gap.skill == "SQL"].iloc[0]
    assert sql.job_postings == 2
    assert sql.demand_pct == pytest.approx(66.7)


def test_candidate_skill_matching_is_case_insensitive():
    gap = build_skills_gap(sample_jobs(), ["python"])
    python = gap.loc[gap.skill == "Python"].iloc[0]
    assert bool(python.candidate_has)


def test_summary_reports_coverage():
    summary = skills_gap_summary(build_skills_gap(sample_jobs(), ["Python"]))
    assert summary["skills_present"] == 1
    assert summary["skills_missing"] == 2
    assert summary["coverage_pct"] == pytest.approx(33.3)


def test_invalid_top_n_rejected():
    with pytest.raises(ValueError):
        build_skills_gap(sample_jobs(), [], top_n=0)
