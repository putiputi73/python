import sys
from pathlib import Path
import pandas as pd
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_data import generate
from analytics import add_skill_columns, extract_skills, validate_jobs, skill_frequency

def test_generator_is_reproducible():
    pd.testing.assert_frame_equal(generate(20, 7), generate(20, 7))

def test_generated_job_ids_are_unique():
    df = generate(100)
    assert df.job_id.is_unique
    assert len(df) == 100

def test_skill_extraction():
    assert set(extract_skills("Python, SQL, Power BI and Excel")) == {"Python","SQL","Power BI","Excel"}

def test_skill_frequency_counts_unique_postings():
    df = generate(30)
    freq = skill_frequency(df)
    assert {"skill","job_postings"} <= set(freq.columns)
    assert (freq.job_postings > 0).all()

def test_missing_columns_rejected():
    with pytest.raises(ValueError):
        validate_jobs(pd.DataFrame({"job_id":["1"]}))

def test_empty_description_rejected():
    df = generate(2)
    df.loc[0,"description"] = ""
    with pytest.raises(ValueError):
        add_skill_columns(df)
