"""Fetch public Kenya job records from the Headcount Labs Jobs API.

Requires HEADCOUNTLABS_API_KEY. The API provider documents a free monthly
record allowance; check its current terms and usage before running large pulls.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd

BASE_URL = "https://api.headcountlabs.com"
OUT = Path(__file__).parent / "data" / "job_postings.csv"


def field_value(item, key, default=""):
    value = item.get(key, default)
    if isinstance(value, dict):
        return value.get("value", default)
    return value if value is not None else default


def classify_sector(title: str, description: str) -> str:
    text = f"{title} {description}".lower()
    rules = [
        ("Technology", ["software", "developer", "data analyst", "it support", "cyber", "technology", "engineer"]),
        ("Finance", ["accountant", "accounting", "finance", "auditor", "credit", "banking", "risk"]),
        ("Health", ["nurse", "clinical", "medical", "health", "pharmacy", "public health"]),
        ("Agriculture", ["agricultur", "agronom", "farm", "livestock", "fisher"]),
        ("Logistics", ["procurement", "supply chain", "logistics", "warehouse", "fleet"]),
        ("NGO & Development", ["ngo", "development", "project officer", "research", "monitoring and evaluation", "meal", "humanitarian"]),
        ("Sales & Marketing", ["sales", "marketing", "business development", "communications"]),
        ("Education", ["teacher", "lecturer", "education", "trainer", "instructor"]),
    ]
    for sector, terms in rules:
        if any(term in text for term in terms):
            return sector
    return "Other / Unclassified"


def normalise_job(job: dict) -> dict:
    title = str(field_value(job, "title", "Not specified"))
    description = str(field_value(job, "description", ""))
    employer = str(field_value(job, "employer_name", "Not specified"))
    locations = job.get("locations") or []
    loc_values = [x.get("value", {}) for x in locations if isinstance(x, dict)]
    location = ", ".join(dict.fromkeys(
        str(x.get("city") or x.get("region") or x.get("country"))
        for x in loc_values if x.get("city") or x.get("region") or x.get("country")
    )) or "Not specified"

    postings = job.get("postings") or []
    posting = postings[0] if postings else {}
    posted = posting.get("source_posted_at") or posting.get("first_seen_at") or job.get("job_first_seen_at")
    posted_date = pd.to_datetime(posted, errors="coerce", utc=True)
    if pd.isna(posted_date):
        posted_date = pd.Timestamp.now(tz="UTC")

    employment = field_value(posting.get("source_data", {}), "employment_type", "")
    if not employment:
        employment = field_value(job, "employment_type", "Not specified")

    url = field_value(posting, "posting_url", "") or field_value(posting, "application_url", "")
    description_lower = description.lower()
    title_lower = title.lower()
    if any(x in title_lower + " " + description_lower for x in ["intern", "graduate trainee", "entry level"]):
        level = "Entry"
    elif any(x in title_lower for x in ["senior", "lead", "manager", "director", "head of"]):
        level = "Senior"
    else:
        level = "Not specified"

    return {
        "job_id": str(job.get("job_id", "")),
        "posted_date": posted_date.strftime("%Y-%m-%d"),
        "job_title": title,
        "employer": employer,
        "sector": classify_sector(title, description),
        "location": location,
        "county": location,
        "experience_level": level,
        "employment_type": str(employment or "Not specified"),
        "education": "Not specified",
        "description": description,
        "source": "Headcount Labs API",
        "source_url": str(url),
        "is_synthetic": False,
    }


def api_get(path: str, api_key: str) -> dict:
    request = Request(
        BASE_URL + path,
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
    )
    for attempt in range(3):
        try:
            with urlopen(request, timeout=60) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            if exc.code in (429, 503) and attempt < 2:
                wait = int(exc.headers.get("Retry-After", "5"))
                if wait <= 120:
                    time.sleep(wait)
                    continue
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Jobs API returned HTTP {exc.code}: {body}") from exc
        except URLError as exc:
            raise RuntimeError(f"Could not reach Jobs API: {exc}") from exc
    raise RuntimeError("Jobs API retry limit reached")


def fetch_jobs(api_key: str, max_pages: int = 2, page_size: int = 100) -> pd.DataFrame:
    if not 1 <= max_pages <= 20:
        raise ValueError("max_pages must be between 1 and 20")
    if not 1 <= page_size <= 250:
        raise ValueError("page_size must be between 1 and 250")

    cursor = None
    records = []
    for _ in range(max_pages):
        params = {"country": "KE", "currentness": "current", "limit": page_size}
        if cursor:
            params["cursor"] = cursor
        payload = api_get("/v1/jobs?" + urlencode(params), api_key)
        records.extend(normalise_job(job) for job in payload.get("data", []))
        cursor = payload.get("next_cursor")
        if not cursor:
            break
    frame = pd.DataFrame(records)
    if not frame.empty:
        frame = frame.drop_duplicates(subset=["job_id"], keep="last")
    return frame


def main():
    parser = argparse.ArgumentParser(description="Fetch current Kenya job adverts into the project dataset.")
    parser.add_argument("--max-pages", type=int, default=2, help="Pages to fetch (1-20); default 2.")
    parser.add_argument("--page-size", type=int, default=100, help="Records per page (1-250); default 100.")
    parser.add_argument("--output", type=Path, default=OUT, help="CSV output path.")
    args = parser.parse_args()

    key = os.getenv("HEADCOUNTLABS_API_KEY")
    if not key:
        raise SystemExit("Missing HEADCOUNTLABS_API_KEY environment variable. See README for setup.")

    jobs = fetch_jobs(key, args.max_pages, args.page_size)
    if jobs.empty:
        raise SystemExit("The API returned no current Kenya job records for this request.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    jobs.to_csv(args.output, index=False)
    print(f"Saved {len(jobs):,} current Kenya job records to {args.output}")
    print("Check source_url and provider attribution requirements before redistributing records.")


if __name__ == "__main__":
    main()
