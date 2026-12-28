"""Explainable candidate-to-market skills gap analysis."""
from __future__ import annotations

import pandas as pd


def build_skills_gap(
    jobs: pd.DataFrame,
    candidate_skills: list[str] | set[str],
    top_n: int = 20,
) -> pd.DataFrame:
    """Compare a candidate's declared skills with advert-level skill demand.

    Counts are based on unique job adverts. No inference is made about candidate
    proficiency; a skill is treated as present only when explicitly selected.
    """
    required = {"job_id", "skills"}
    missing = required - set(jobs.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if top_n < 1:
        raise ValueError("top_n must be positive")

    total = jobs["job_id"].nunique()
    if total == 0:
        return pd.DataFrame(columns=[
            "skill", "job_postings", "demand_pct", "candidate_has", "priority_score"
        ])

    exploded = jobs[["job_id", "skills"]].explode("skills").dropna()
    demand = (
        exploded.groupby("skills")["job_id"].nunique()
        .rename("job_postings").reset_index()
        .rename(columns={"skills": "skill"})
    )
    selected = {str(skill).strip().casefold() for skill in candidate_skills}
    demand["candidate_has"] = demand["skill"].str.casefold().isin(selected)
    demand["demand_pct"] = (demand["job_postings"] / total * 100).round(1)
    # Priority is transparent: market prevalence for skills not yet selected.
    demand["priority_score"] = demand["demand_pct"].where(~demand["candidate_has"], 0)
    return demand.sort_values(
        ["candidate_has", "priority_score", "job_postings"],
        ascending=[True, False, False],
    ).head(top_n).reset_index(drop=True)


def skills_gap_summary(gap: pd.DataFrame) -> dict[str, int | float]:
    if gap.empty:
        return {"skills_tracked": 0, "skills_present": 0, "skills_missing": 0,
                "coverage_pct": 0.0}
    present = int(gap["candidate_has"].sum())
    total = len(gap)
    return {
        "skills_tracked": total,
        "skills_present": present,
        "skills_missing": total - present,
        "coverage_pct": round(present / total * 100, 1),
    }
