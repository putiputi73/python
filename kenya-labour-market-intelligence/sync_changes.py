"""Apply Headcount Labs created/updated/expired events using a durable cursor."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
from urllib.parse import urlencode

from fetch_jobs import OUT, api_get
from storage import DEFAULT_DB, apply_change_page, get_metadata, load_jobs


def main() -> None:
    parser = argparse.ArgumentParser(description="Incrementally sync Kenya job changes.")
    parser.add_argument("--since", help="RFC3339 timestamp for the first run only, e.g. 2026-12-18T00:00:00Z.")
    parser.add_argument("--max-pages", type=int, default=1, help="Maximum pages per run (1-100).")
    parser.add_argument("--limit", type=int, default=100, help="Events per page (1-1000).")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()

    if not 1 <= args.max_pages <= 100 or not 1 <= args.limit <= 1000:
        raise SystemExit("max-pages must be 1-100 and limit must be 1-1000.")
    api_key = os.getenv("HEADCOUNTLABS_API_KEY")
    if not api_key:
        raise SystemExit("Missing HEADCOUNTLABS_API_KEY. Set it in your protected terminal.")
    cursor = get_metadata("jobs_changes_cursor", args.db)
    since = args.since or get_metadata("jobs_changes_since", args.db)
    if not cursor and not since:
        raise SystemExit("Run sync_jobs.py for the initial backfill first; it records the correct changes-feed watermark.")

    total = {"events": 0, "inserted": 0, "updated": 0, "expired": 0, "skipped": 0}
    for page_no in range(args.max_pages):
        params = {"limit": args.limit, "types": "created,updated,expired"}
        if cursor:
            params["after"] = cursor
        else:
            params["since"] = since
        page = api_get("/v1/jobs/changes?" + urlencode(params), api_key)
        events = page.get("data", [])
        next_cursor = page.get("resume_cursor")
        stats = apply_change_page(events, next_cursor, args.db)
        for key in total:
            total[key] += stats[key]
        cursor = next_cursor
        if not page.get("has_more"):
            break
        if not cursor:
            raise RuntimeError("API says more changes exist but returned no resume_cursor.")

    snapshot = load_jobs(args.db)
    if not snapshot.empty:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        snapshot.to_csv(args.output, index=False)
    print("Change-feed sync complete:", total)
    print(f"Stored jobs: {len(snapshot):,}; database: {args.db}; dashboard CSV: {args.output}")
    print("Expired adverts are retained with is_active=False for historical analysis.")


if __name__ == "__main__":
    main()
