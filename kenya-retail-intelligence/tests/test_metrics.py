import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_data import generate_transactions

def test_generator_is_reproducible():
    a = generate_transactions(100, seed=7)
    b = generate_transactions(100, seed=7)
    assert a.equals(b)

def test_financial_metrics_are_consistent():
    df = generate_transactions(250, seed=11)
    assert (df["revenue_kes"] >= 0).all()
    assert (df["cost_kes"] >= 0).all()
    assert (df["gross_profit_kes"] == (df["revenue_kes"] - df["cost_kes"]).round(2)).all()

def test_expected_schema_and_row_count():
    df = generate_transactions(75)
    assert len(df) == 75
    assert df["transaction_id"].is_unique
    assert {"branch", "county", "category", "payment_method"}.issubset(df.columns)

def test_rejects_non_positive_row_count():
    import pytest
    with pytest.raises(ValueError):
        generate_transactions(0)
