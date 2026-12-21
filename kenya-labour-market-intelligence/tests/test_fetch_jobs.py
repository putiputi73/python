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



def test_normalise_preserves_published_pay_without_converting_units():
    job = {
        "job_id": "pay-123",
        "title": {"state": "known", "value": "Data Analyst"},
        "employer_name": {"state": "known", "value": "Example Kenya"},
        "description": {"state": "known", "value": "Python and SQL required."},
        "locations": [{"state": "known", "value": {"city": "Nairobi", "country": "KE"}}],
        "postings": [{
            "posting_status": "listed",
            "source": "example_board",
            "pay": {"state": "known", "value": {
                "min": 120000, "max": 180000, "currency": "KES", "interval": "month"
            }},
            "attribution": {},
        }],
    }
    row = normalise_job(job)
    assert row["pay_min"] == 120000
    assert row["pay_max"] == 180000
    assert row["pay_currency"] == "KES"
    assert row["pay_interval"] == "month"
    assert row["pay_range_count"] == 1


def test_unknown_pay_is_not_invented():
    job = {
        "job_id": "no-pay",
        "title": {"state": "known", "value": "Research Assistant"},
        "description": {"state": "known", "value": "Research and data collection."},
        "locations": [{"state": "known", "value": {"city": "Nairobi", "country": "KE"}}],
        "postings": [{"posting_status": "listed", "pay": {"state": "source_omitted"}}],
    }
    row = normalise_job(job)
    assert row["pay_min"] is None
    assert row["pay_max"] is None
    assert row["pay_currency"] == ""


def test_multiple_published_pay_ranges_are_preserved_not_collapsed():
    job = {
        "job_id": "multi-pay",
        "title": {"state": "known", "value": "Engineer"},
        "description": {"state": "known", "value": "Engineering role."},
        "locations": [{"state": "known", "value": {"city": "Nairobi", "country": "KE"}}],
        "postings": [{
            "posting_status": "listed",
            "pay": {"state": "known", "value": {"ranges": [
                {"min": 100000, "max": 150000, "currency": "KES", "interval": "month"},
                {"min": 180000, "max": 220000, "currency": "KES", "interval": "month"}
            ]}}
        }]
    }
    row = normalise_job(job)
    assert row["pay_min"] is None
    assert row["pay_max"] is None
    assert row["pay_range_count"] == 2
    assert '"min": 100000' in row["pay_ranges_json"]
