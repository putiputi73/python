"""Fetch current Kenya adverts, upsert them into SQLite, and refresh the dashboard CSV."""
from __future__ import annotations

import argparse
import os
from datetime import datetime, timezone
from pathlib import Path

from fetch_jobs import fetch_jobs, OUT
from storage import DEFAULT_DB, get_metadata, load_jobs, set_metadata, upsert_jobs


def main() -> None:
    parser = argparse.ArgumentParser(description="Synchronise Kenya job adverts into SQLite.")
    parser.add_argument("--max-pages", type=int, default=2, help="Pages to fetch (1-20).")
    parser.add_argument("--page-size", type=int, default=100, help="Records per page (1-250).")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite database path.")
    parser.add_argument("--output", type=Path, default=OUT, help="Dashboard CSV export path.")
    args = parser.parse_args()

    api_key = os.getenv("HEADCOUNTLABS_API_KEY")
    if not api_key:
        raise SystemExit("Missing HEADCOUNTLABS_API_KEY. Set it in your protected terminal; never commit it.")

    if not get_metadata("jobs_changes_since", args.db):
        watermark = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        set_metadata("jobs_changes_since", watermark, args.db)
        print(f"Saved initial changes-feed watermark: {watermark}")

    fresh = fetch_jobs(api_key, max_pages=args.max_pages, page_size=args.page_size)
    if fresh.empty:
        raise SystemExit("No usable records returned; existing database and CSV were left unchanged.")

    stats = upsert_jobs(fresh, args.db)
    complete = load_jobs(args.db)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    complete.to_csv(args.output, index=False)

    print(
        f"Fetched {stats['fetched']:,}; inserted {stats['inserted']:,}; "
        f"updated {stats['updated']:,}; stored total {len(complete):,}."
    )
    print(f"SQLite: {args.db}")
    print(f"Dashboard CSV: {args.output}")
    print("Check source attribution requirements before redistributing records.")


if __name__ == "__main__":
    main()
