"""Cleaning, validation and explainable labour-market analytics."""
from __future__ import annotations

from itertools import combinations
import re

import pandas as pd

REQUIRED = {"job_id", "posted_date", "job_title", "sector", "location",
            "experience_level", "employment_type", "education", "description",
            "source", "is_synthetic"}

SKILL_PATTERNS = {
    "Python": r"\bpython\b|\bpandas\b|\bnumpy\b",
    "SQL": r"\bsql\b|postgresql|mysql",
    "Excel": r"\bexcel\b|pivot tables",
    "Power BI": r"power\s?bi|\bdax\b",
    "Tableau": r"\btableau\b",
    "Statistics": r"statistics|regression|statistical analysis",
    "Research": r"research|data collection|survey design",
    "M&E": r"\bm&e\b|monitoring and evaluation|\bmeal\b",
    "Communication": r"communication|report writing|stakeholder engagement",
    "Project Management": r"project management|work planning",
    "Accounting": r"accounting|\bifrs\b|quickbooks",
    "GIS": r"\bgis\b|qgis|arcgis",
    "Machine Learning": r"machine learning|scikit-learn",
    "Cloud": r"\baws\b|\bazure\b|cloud computing",
    "JavaScript": r"\bjavascript\b|\breact\b|\bnode\.js\b",
    "R": r"\br programming\b|\brstudio\b",
    "Cybersecurity": r"cybersecurity|information security|penetration testing",
    "Procurement": r"procurement|supplier management|tendering",
    "Monitoring": r"monitoring|evaluation|results framework",
}

ROLE_FAMILIES = {
    "Data & Analytics": r"data analyst|data scientist|business intelligence|\bbi analyst\b",
    "Software & IT": r"software|developer|programmer|it support|systems administrator",
    "Finance & Accounting": r"accountant|accounting|accounts assistant|finance officer|auditor|bookkeeper",
    "Research & M&E": r"research|monitoring and evaluation|\bmeal\b|m&e officer",
    "Operations & Supply Chain": r"procurement|logistics|supply chain|operations",
    "Sales & Marketing": r"sales|marketing|business development",
    "Health & Social Services": r"nurse|clinical|social worker|public health",
    "Education & Training": r"teacher|lecturer|trainer|education officer",
}


def validate_jobs(df: pd.DataFrame) -> None:
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if df["job_id"].isna().any() or df["job_id"].astype(str).str.strip().eq("").any():
        raise ValueError("job_id must be present and non-empty")
    if df["job_id"].duplicated().any():
        raise ValueError("job_id must be unique")
    if df["description"].fillna("").astype(str).str.strip().eq("").any():
        raise ValueError("description cannot be empty")


def extract_skills(description: str) -> list[str]:
    text = str(description).lower()
    return [skill for skill, pattern in SKILL_PATTERNS.items()
            if re.search(pattern, text, flags=re.I)]


def classify_role(title: str) -> str:
    text = str(title).lower()
    for family, pattern in ROLE_FAMILIES.items():
        if re.search(pattern, text, flags=re.I):
            return family
    return "Other / Unclassified"


def add_skill_columns(df: pd.DataFrame) -> pd.DataFrame:
    validate_jobs(df)
    out = df.copy()
    combined = out["job_title"].fillna("").astype(str) + " " + out["description"].fillna("").astype(str)
    out["skills"] = combined.apply(extract_skills)
    out["skill_count"] = out["skills"].str.len()
    out["role_family"] = out["job_title"].apply(classify_role)
    out["description_length"] = out["description"].fillna("").astype(str).str.len()
    return out


def skill_frequency(df: pd.DataFrame) -> pd.DataFrame:
    data = add_skill_columns(df)
    total = data["job_id"].nunique()
    exploded = data[["job_id", "skills"]].explode("skills").dropna()
    result = (exploded.groupby("skills").agg(job_postings=("job_id", "nunique"))
              .sort_values("job_postings", ascending=False).reset_index()
              .rename(columns={"skills": "skill"}))
    if total:
        result["posting_share_pct"] = (result["job_postings"] / total * 100).round(1)
    return result


def skill_cooccurrence(df: pd.DataFrame, min_pair_count: int = 2) -> pd.DataFrame:
    """Count advert-level pairs; each skill pair contributes at most once per advert."""
    data = add_skill_columns(df)
    counts: dict[tuple[str, str], int] = {}
    for skills in data["skills"]:
        for pair in combinations(sorted(set(skills)), 2):
            counts[pair] = counts.get(pair, 0) + 1
    rows = [{"skill_a": a, "skill_b": b, "job_postings": n}
            for (a, b), n in counts.items() if n >= min_pair_count]
    return pd.DataFrame(rows, columns=["skill_a", "skill_b", "job_postings"]).sort_values(
        "job_postings", ascending=False, ignore_index=True)


def monthly_skill_demand(df: pd.DataFrame) -> pd.DataFrame:
    """Return monthly skill-advert counts, not estimates of worker demand."""
    data = add_skill_columns(df)
    data["month"] = pd.to_datetime(data["posted_date"], errors="coerce").dt.to_period("M").astype(str)
    exploded = data[["job_id", "month", "skills"]].explode("skills").dropna()
    if exploded.empty:
        return pd.DataFrame(columns=["month", "skill", "job_postings"])
    return (exploded.groupby(["month", "skills"])["job_id"].nunique()
            .rename("job_postings").reset_index().rename(columns={"skills": "skill"}))


def role_family_frequency(df: pd.DataFrame) -> pd.DataFrame:
    data = add_skill_columns(df)
    return (data.groupby("role_family")["job_id"].nunique()
            .sort_values(ascending=False).rename("job_postings").reset_index())
