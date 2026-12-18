import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from storage import apply_change_page, get_metadata, load_jobs


def test_change_events_are_idempotent_and_expiry_is_retained(tmp_path):
    db = tmp_path / "changes.sqlite3"
    created = {
        "event_id": "evt-1", "type": "created", "job_id": "job-1",
        "occurred_at": "2026-12-18T00:00:00Z",
        "job": {
            "job_id": "job-1",
            "title": {"state": "known", "value": "Data Analyst"},
            "employer_name": {"state": "known", "value": "Example"},
            "description": {"state": "known", "value": "Python and SQL"},
            "locations": [{"state": "known", "value": {"city": "Nairobi", "country": "KE"}}],
            "postings": [],
        },
    }
    assert apply_change_page([created], "opaque-cursor-1", db)["inserted"] == 1
    assert apply_change_page([created], "opaque-cursor-1", db)["skipped"] == 1
    expired = {"event_id": "evt-2", "type": "expired", "job_id": "job-1",
               "occurred_at": "2026-12-18T01:00:00Z"}
    assert apply_change_page([expired], "opaque-cursor-2", db)["expired"] == 1
    rows = load_jobs(db).set_index("job_id")
    assert rows.loc["job-1", "is_active"] == False
    assert get_metadata("jobs_changes_cursor", db) == "opaque-cursor-2"
