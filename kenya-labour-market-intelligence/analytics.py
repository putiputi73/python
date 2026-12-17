"""Cleaning, validation and skill extraction for job advert records."""
import re
import pandas as pd

REQUIRED = {"job_id","posted_date","job_title","sector","location","experience_level","employment_type","education","description","source","is_synthetic"}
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
}

def validate_jobs(df: pd.DataFrame) -> None:
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if df["job_id"].isna().any() or df["job_id"].duplicated().any():
        raise ValueError("job_id must be present and unique")
    if df["description"].fillna("").str.strip().eq("").any():
        raise ValueError("description cannot be empty")

def extract_skills(description: str) -> list[str]:
    text = str(description).lower()
    return [skill for skill, pattern in SKILL_PATTERNS.items() if re.search(pattern, text, flags=re.I)]

def add_skill_columns(df: pd.DataFrame) -> pd.DataFrame:
    validate_jobs(df)
    out = df.copy()
    out["skills"] = out["description"].apply(extract_skills)
    out["skill_count"] = out["skills"].str.len()
    return out

def skill_frequency(df: pd.DataFrame) -> pd.DataFrame:
    data = add_skill_columns(df)
    exploded = data[["job_id","skills"]].explode("skills").dropna()
    return (exploded.groupby("skills").agg(job_postings=("job_id","nunique"))
            .sort_values("job_postings", ascending=False).reset_index()
            .rename(columns={"skills":"skill"}))
