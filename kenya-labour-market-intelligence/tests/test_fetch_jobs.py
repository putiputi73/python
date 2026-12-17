import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fetch_jobs import normalise_job, value_of


def test_state_field_unwraps_known_and_derived_values():
    assert value_of({"state": "known", "value": "Analyst"}) == "Analyst"
    assert value_of({"state": "derived", "value": "remote"}) == "remote"
    assert value_of({"state": "source_omitted"}) == ""


def test_normalise_real_api_shape_and_attribution():
    job = {
        "job_id": "abc-123",
        "title": {"state": "known", "value": "Data Analyst"},
        "employer_name": {"state": "known", "value": "Example Kenya"},
        "description": {"state": "known", "value": "Python, SQL and Excel required."},
        "locations": [{"state": "known", "value": {"city": "Nairobi", "country": "KE"}}],
        "job_first_seen_at": "2026-12-01T10:00:00Z",
        "postings": [{
            "posting_status": "listed",
            "source": "greenhouse",
            "posting_url": {"state": "known", "value": "https://example.org/jobs/1"},
            "source_posted_at": "2026-11-30T10:00:00Z",
            "source_data": {"employment_type": "Full-time"},
            "attribution": {"required": True, "text": "Source credit", "link": "https://example.org"},
        }],
    }
    row = normalise_job(job)
    assert row["job_title"] == "Data Analyst"
    assert row["employer"] == "Example Kenya"
    assert "Nairobi" in row["location"]
    assert row["employment_type"] == "Full-time"
    assert row["source_url"] == "https://example.org/jobs/1"
    assert row["attribution_required"] is True
    assert row["is_synthetic"] is False
