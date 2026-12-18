"""Idempotent SQLite store for job snapshots and change-feed checkpoints."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

DEFAULT_DB = Path(__file__).parent / "data" / "jobs.sqlite3"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(db_path: str | Path = DEFAULT_DB) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("""CREATE TABLE IF NOT EXISTS jobs (
        job_id TEXT PRIMARY KEY, payload TEXT NOT NULL,
        first_synced_at TEXT NOT NULL, last_synced_at TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS sync_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT, synced_at TEXT NOT NULL,
        fetched INTEGER NOT NULL, inserted INTEGER NOT NULL, updated INTEGER NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS metadata (
        key TEXT PRIMARY KEY, value TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS applied_events (
        event_id TEXT PRIMARY KEY, applied_at TEXT NOT NULL)""")
    conn.commit()
    return conn


def upsert_jobs(frame: pd.DataFrame, db_path: str | Path = DEFAULT_DB) -> dict[str, int]:
    if "job_id" not in frame.columns:
        raise ValueError("Input dataframe must contain job_id")
    now = _now()
    inserted = updated = 0
    with connect(db_path) as conn:
        for row in frame.to_dict(orient="records"):
            job_id = str(row.get("job_id", "")).strip()
            if not job_id:
                continue
            payload = json.dumps(row, ensure_ascii=False, sort_keys=True, default=str)
            existing = conn.execute("SELECT payload FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            if existing is None:
                conn.execute("INSERT INTO jobs VALUES(?,?,?,?)", (job_id, payload, now, now))
                inserted += 1
            elif existing[0] != payload:
                conn.execute("UPDATE jobs SET payload=?,last_synced_at=? WHERE job_id=?", (payload, now, job_id))
                updated += 1
        conn.execute("INSERT INTO sync_log(synced_at,fetched,inserted,updated) VALUES(?,?,?,?)",
                     (now, len(frame), inserted, updated))
    return {"fetched": len(frame), "inserted": inserted, "updated": updated}


def set_metadata(key: str, value: str, db_path: str | Path = DEFAULT_DB) -> None:
    with connect(db_path) as conn:
        conn.execute("INSERT INTO metadata(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


def get_metadata(key: str, db_path: str | Path = DEFAULT_DB) -> str | None:
    with connect(db_path) as conn:
        row = conn.execute("SELECT value FROM metadata WHERE key=?", (key,)).fetchone()
    return row[0] if row else None


def apply_change_page(events: list[dict], resume_cursor: str | None,
                      db_path: str | Path = DEFAULT_DB) -> dict[str, int]:
    """Apply one feed page and checkpoint its cursor in the same transaction."""
    from fetch_jobs import is_kenya_job, normalise_job

    now = _now()
    inserted = updated = expired = skipped = 0
    with connect(db_path) as conn:
        for event in events:
            event_id = str(event.get("event_id", ""))
            if event_id and conn.execute("SELECT 1 FROM applied_events WHERE event_id=?", (event_id,)).fetchone():
                skipped += 1
                continue
            kind = event.get("type")
            job_id = str(event.get("job_id", "")).strip()
            if kind in {"created", "updated"} and isinstance(event.get("job"), dict):
                job = event["job"]
                row_job_id = str(job.get("job_id") or job_id)
                old = conn.execute("SELECT payload FROM jobs WHERE job_id=?", (row_job_id,)).fetchone()
                if is_kenya_job(job):
                    row = normalise_job(job)
                    row["is_active"] = True
                    payload = json.dumps(row, ensure_ascii=False, sort_keys=True, default=str)
                    if old is None:
                        conn.execute("INSERT INTO jobs VALUES(?,?,?,?)", (row["job_id"], payload, now, now))
                        inserted += 1
                    elif old[0] != payload:
                        conn.execute("UPDATE jobs SET payload=?,last_synced_at=? WHERE job_id=?",
                                     (payload, now, row["job_id"]))
                        updated += 1
                elif old is not None:
                    row = json.loads(old[0])
                    row["is_active"] = False
                    row["out_of_scope"] = True
                    row["closed_at"] = event.get("occurred_at", now)
                    conn.execute("UPDATE jobs SET payload=?,last_synced_at=? WHERE job_id=?",
                                 (json.dumps(row, ensure_ascii=False, sort_keys=True), now, row_job_id))
                    expired += 1
            elif kind == "expired" and job_id:
                old = conn.execute("SELECT payload FROM jobs WHERE job_id=?", (job_id,)).fetchone()
                if old:
                    row = json.loads(old[0])
                    row["is_active"] = False
                    row["closed_at"] = event.get("occurred_at", now)
                    conn.execute("UPDATE jobs SET payload=?,last_synced_at=? WHERE job_id=?",
                                 (json.dumps(row, ensure_ascii=False, sort_keys=True), now, job_id))
                    expired += 1
            if event_id:
                conn.execute("INSERT OR IGNORE INTO applied_events VALUES(?,?)", (event_id, now))
        if resume_cursor:
            conn.execute("INSERT INTO metadata(key,value) VALUES('jobs_changes_cursor',?) "
                         "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (resume_cursor,))
        conn.execute("INSERT INTO sync_log(synced_at,fetched,inserted,updated) VALUES(?,?,?,?)",
                     (now, len(events), inserted, updated))
    return {"events": len(events), "inserted": inserted, "updated": updated,
            "expired": expired, "skipped": skipped}


def load_jobs(db_path: str | Path = DEFAULT_DB) -> pd.DataFrame:
    with connect(db_path) as conn:
        rows = conn.execute("SELECT payload FROM jobs ORDER BY job_id").fetchall()
    return pd.DataFrame([json.loads(row[0]) for row in rows]) if rows else pd.DataFrame()


def sync_history(db_path: str | Path = DEFAULT_DB) -> pd.DataFrame:
    with connect(db_path) as conn:
        return pd.read_sql_query(
            "SELECT synced_at,fetched,inserted,updated FROM sync_log ORDER BY id", conn)
