"""Small, idempotent SQLite store for job-advert snapshots."""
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
    conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            job_id TEXT PRIMARY KEY,
            payload TEXT NOT NULL,
            first_synced_at TEXT NOT NULL,
            last_synced_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sync_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            synced_at TEXT NOT NULL,
            fetched INTEGER NOT NULL,
            inserted INTEGER NOT NULL,
            updated INTEGER NOT NULL
        )
    """)
    conn.commit()
    return conn


def upsert_jobs(frame: pd.DataFrame, db_path: str | Path = DEFAULT_DB) -> dict[str, int]:
    """Insert new IDs and update changed records; repeated syncs are safe."""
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
            existing = conn.execute(
                "SELECT payload FROM jobs WHERE job_id = ?", (job_id,)
            ).fetchone()
            if existing is None:
                conn.execute(
                    "INSERT INTO jobs(job_id,payload,first_synced_at,last_synced_at) VALUES(?,?,?,?)",
                    (job_id, payload, now, now),
                )
                inserted += 1
            elif existing[0] != payload:
                conn.execute(
                    "UPDATE jobs SET payload=?, last_synced_at=? WHERE job_id=?",
                    (payload, now, job_id),
                )
                updated += 1
        conn.execute(
            "INSERT INTO sync_log(synced_at,fetched,inserted,updated) VALUES(?,?,?,?)",
            (now, len(frame), inserted, updated),
        )
    return {"fetched": len(frame), "inserted": inserted, "updated": updated}


def load_jobs(db_path: str | Path = DEFAULT_DB) -> pd.DataFrame:
    """Return the latest stored snapshot, one row per canonical job ID."""
    with connect(db_path) as conn:
        rows = conn.execute("SELECT payload FROM jobs ORDER BY job_id").fetchall()
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame([json.loads(row[0]) for row in rows])


def sync_history(db_path: str | Path = DEFAULT_DB) -> pd.DataFrame:
    with connect(db_path) as conn:
        return pd.read_sql_query(
            "SELECT synced_at, fetched, inserted, updated FROM sync_log ORDER BY id",
            conn,
        )
