import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from storage import load_jobs, sync_history, upsert_jobs


def test_upsert_is_idempotent_and_updates_changed_records(tmp_path):
    db = tmp_path / "test.sqlite3"
    first = pd.DataFrame([
        {"job_id": "job-1", "job_title": "Analyst", "is_synthetic": False},
        {"job_id": "job-2", "job_title": "Accountant", "is_synthetic": False},
    ])

    assert upsert_jobs(first, db) == {"fetched": 2, "inserted": 2, "updated": 0}
    assert upsert_jobs(first, db) == {"fetched": 2, "inserted": 0, "updated": 0}

    changed = pd.DataFrame([
        {"job_id": "job-1", "job_title": "Senior Analyst", "is_synthetic": False},
        {"job_id": "job-3", "job_title": "Researcher", "is_synthetic": False},
    ])
    assert upsert_jobs(changed, db) == {"fetched": 2, "inserted": 1, "updated": 1}

    stored = load_jobs(db).set_index("job_id")
    assert len(stored) == 3
    assert stored.loc["job-1", "job_title"] == "Senior Analyst"
    assert len(sync_history(db)) == 3
