"""Generate reproducible synthetic Kenyan job-advert data for demos and tests."""
from pathlib import Path
import numpy as np
import pandas as pd

OUT = Path(__file__).parent / "data" / "job_postings.csv"

TITLES = {
    "Technology": ["Python Developer", "Data Analyst", "IT Support Officer", "Software Engineer", "Cybersecurity Analyst", "BI Developer"],
    "Finance": ["Accountant", "Credit Analyst", "Finance Officer", "Auditor", "Risk Analyst"],
    "Health": ["Clinical Officer", "Nurse", "Public Health Officer", "Medical Records Officer"],
    "Agriculture": ["Agronomist", "Field Officer", "Agricultural Economist", "M&E Officer"],
    "Logistics": ["Procurement Officer", "Supply Chain Analyst", "Fleet Coordinator", "Warehouse Supervisor"],
    "NGO & Development": ["Project Officer", "MEAL Officer", "Research Assistant", "Data Manager", "Grants Officer"],
    "Sales & Marketing": ["Sales Executive", "Digital Marketing Officer", "Business Development Officer"],
}
SKILLS = {
    "Python": ["Python", "pandas", "NumPy"],
    "SQL": ["SQL", "PostgreSQL", "MySQL"],
    "Excel": ["Excel", "Microsoft Excel", "Pivot Tables"],
    "Power BI": ["Power BI", "DAX"],
    "Tableau": ["Tableau"],
    "Statistics": ["statistics", "regression", "statistical analysis"],
    "Research": ["research", "data collection", "survey design"],
    "M&E": ["M&E", "monitoring and evaluation", "MEAL"],
    "Communication": ["communication", "report writing", "stakeholder engagement"],
    "Project Management": ["project management", "work planning"],
    "Accounting": ["accounting", "IFRS", "QuickBooks"],
    "GIS": ["GIS", "QGIS", "ArcGIS"],
    "Machine Learning": ["machine learning", "scikit-learn"],
    "Cloud": ["AWS", "Azure", "cloud computing"],
}
LOCATIONS = ["Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret", "Thika", "Remote"]
LEVELS = ["Entry", "Mid", "Senior"]
CONTRACTS = ["Permanent", "Fixed-term", "Contract", "Internship"]

def generate(n: int = 1200, seed: int = 42) -> pd.DataFrame:
    if n < 1:
        raise ValueError("n must be positive")
    rng = np.random.default_rng(seed)
    sectors = list(TITLES)
    rows = []
    for i in range(n):
        sector = str(rng.choice(sectors))
        title = str(rng.choice(TITLES[sector]))
        location = str(rng.choice(LOCATIONS, p=[.48,.13,.10,.09,.07,.05,.08]))
        level = str(rng.choice(LEVELS, p=[.35,.48,.17]))
        chosen = rng.choice(list(SKILLS), size=int(rng.integers(3, 8)), replace=False)
        phrases = [str(rng.choice(SKILLS[s])) for s in chosen]
        # Deliberately create realistic variation in wording and advert dates.
        description = f"{title}. {sector} role based in {location}. Required skills: " + ", ".join(phrases) + ". Strong communication and teamwork required."
        if rng.random() < .30:
            description += " A bachelor's degree and relevant experience are preferred."
        if rng.random() < .12:
            description += " Applicants with a master's degree are encouraged."
        rows.append({
            "job_id": f"KE-{i+1:05d}",
            "posted_date": pd.Timestamp("2025-01-01") + pd.Timedelta(days=int(rng.integers(0, 700))),
            "job_title": title, "sector": sector, "location": location,
            "county": {"Nairobi":"Nairobi","Mombasa":"Mombasa","Kisumu":"Kisumu","Nakuru":"Nakuru","Eldoret":"Uasin Gishu","Thika":"Kiambu","Remote":"Remote"}.get(location, location),
            "experience_level": level, "employment_type": str(rng.choice(CONTRACTS)),
            "education": str(rng.choice(["Diploma","Bachelor's","Master's","Not specified"], p=[.16,.53,.17,.14])),
            "description": description,
            "source": "SYNTHETIC_DEMO", "is_synthetic": True,
        })
    df = pd.DataFrame(rows)
    df["posted_date"] = pd.to_datetime(df["posted_date"]).dt.strftime("%Y-%m-%d")
    return df

if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    generate().to_csv(OUT, index=False)
    print(f"Wrote {OUT}")
