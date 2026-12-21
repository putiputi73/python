"""Fetch public Kenya job records from the Headcount Labs Jobs API.

Requires HEADCOUNTLABS_API_KEY. Uses the provider's documented REST API.
Keep credentials server-side and comply with provider/source attribution terms.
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

BASE_URL = os.getenv("HEADCOUNTLABS_BASE_URL", "https://api.headcountlabs.com")
OUT = Path(__file__).parent / "data" / "job_postings.csv"


def value_of(field, default=""):
    """Unwrap Headcount Labs state-bearing fields without confusing unknown with text."""
    if isinstance(field, dict):
        return field.get("value") if field.get("state") in {"known", "derived"} else default
    return field if field is not None else default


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


def is_kenya_job(job: dict) -> bool:
    """The changes feed is global; only persist records explicitly located in Kenya."""
    for entry in job.get("locations") or []:
        location = value_of(entry, {})
        if not isinstance(location, dict):
            continue
        country = str(location.get("country") or location.get("country_code") or "").strip().upper()
        if country in {"KE", "KENYA"}:
            return True
    country = str(job.get("country") or job.get("country_code") or "").strip().upper()
    return country in {"KE", "KENYA"}


def normalise_job(job: dict) -> dict:
    title = str(value_of(job.get("title"), "Not specified"))
    description = str(value_of(job.get("description"), ""))
    employer = str(value_of(job.get("employer_name"), "Not specified"))

    location_parts = []
    for entry in job.get("locations") or []:
        loc = value_of(entry, {})
        if isinstance(loc, dict):
            label = ", ".join(str(loc[k]) for k in ("city", "region", "country") if loc.get(k))
            if label:
                location_parts.append(label)
    location = " | ".join(dict.fromkeys(location_parts)) or "Not specified"

    postings = job.get("postings") or []
    posting = next((p for p in postings if p.get("posting_status") == "listed"), postings[0] if postings else {})
    source_data = posting.get("source_data") or {}
    posted = posting.get("source_posted_at") or posting.get("first_seen_at") or job.get("job_first_seen_at")
    posted_date = pd.to_datetime(posted, errors="coerce", utc=True)
    if pd.isna(posted_date):
        posted_date = pd.Timestamp.now(tz="UTC")

    employment = source_data.get("employment_type") or "Not specified"
    url = value_of(posting.get("posting_url")) or value_of(posting.get("application_url"))
    source = posting.get("source") or "Headcount Labs API"
    text = f"{title} {description}".lower()
    if any(x in text for x in ["intern", "graduate trainee", "entry level", "junior"]):
        level = "Entry"
    elif any(x in title.lower() for x in ["senior", "lead", "manager", "director", "head of"]):
        level = "Senior"
    else:
        level = "Not specified"

    attribution = posting.get("attribution") or {}
    pay = value_of(posting.get("pay"), {})
    if not isinstance(pay, dict):
        pay = {}
    pay_ranges = pay.get("ranges") if isinstance(pay.get("ranges"), list) else []
    # Do not collapse multiple published pay bands into one misleading range.
    if len(pay_ranges) > 1:
        primary_pay = {}
    elif pay_ranges and isinstance(pay_ranges[0], dict):
        primary_pay = pay_ranges[0]
    else:
        primary_pay = pay
    pay_min = primary_pay.get("min")
    pay_max = primary_pay.get("max")
    pay_currency = primary_pay.get("currency")
    pay_interval = primary_pay.get("interval")
    return {
        "job_id": str(job.get("job_id", "")),
        "posted_date": posted_date.strftime("%Y-%m-%d"),
        "job_title": title,
        "employer": employer,
        "sector": classify_sector(title, description),
        "location": location,
        "county": "Not specified",
        "experience_level": level,
        "employment_type": str(employment),
        "education": "Not specified",
        "description": description,
        "source": str(source),
        "source_url": str(url or ""),
        "attribution_required": bool(attribution.get("required")),
        "attribution_text": str(attribution.get("text") or ""),
        "attribution_link": str(attribution.get("link") or ""),
        "pay_min": pay_min,
        "pay_max": pay_max,
        "pay_currency": str(pay_currency or ""),
        "pay_interval": str(pay_interval or ""),
        "pay_range_count": len(pay_ranges) if pay_ranges else int(bool(primary_pay)),
        "pay_ranges_json": json.dumps(pay_ranges, ensure_ascii=False) if pay_ranges else "",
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
                if 0 < wait <= 120:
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
        params = {
            "country": "KE",
            "currentness": "current",
            "include": "source_data",
            "limit": page_size,
        }
        if cursor:
            params["cursor"] = cursor
        payload = api_get("/v1/jobs?" + urlencode(params), api_key)
        records.extend(normalise_job(job) for job in payload.get("data", []))
        cursor = payload.get("next_cursor")
        if not cursor:
            break

    columns = [
        "job_id", "posted_date", "job_title", "employer", "sector", "location",
        "county", "experience_level", "employment_type", "education", "description",
        "source", "source_url", "attribution_required", "attribution_text",
        "attribution_link", "pay_min", "pay_max", "pay_currency", "pay_interval",
        "pay_range_count", "pay_ranges_json", "is_synthetic",
    ]
    frame = pd.DataFrame(records, columns=columns)
    if not frame.empty:
        frame = frame[frame["job_id"].ne("")].drop_duplicates(subset=["job_id"], keep="last")
        frame["description"] = frame["description"].fillna("").astype(str)
        frame = frame[frame["description"].str.strip().ne("")]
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
        raise SystemExit("The API returned no usable current Kenya job records for this request.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    jobs.to_csv(args.output, index=False)
    print(f"Saved {len(jobs):,} current Kenya job records to {args.output}")
    print("Review attribution_required, attribution_text and attribution_link before displaying or redistributing records.")


if __name__ == "__main__":
    main()
