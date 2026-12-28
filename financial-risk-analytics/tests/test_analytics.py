import numpy as np
import pandas as pd
import pytest

from analytics import calculate_returns, portfolio_returns, risk_metrics, validate_prices


def prices():
    return pd.DataFrame({"A": [100, 110, 99], "B": [100, 100, 110]},
                        index=pd.date_range("2024-01-01", periods=3))


def test_simple_returns():
    result = calculate_returns(prices())
    assert result.iloc[0]["A"] == pytest.approx(0.10)
    assert result.iloc[1]["A"] == pytest.approx(-0.10)


def test_portfolio_weights_normalize():
    returns = calculate_returns(prices())
    result = portfolio_returns(returns, {"A": 1, "B": 1})
    assert result.iloc[0] == pytest.approx((0.10 + 0.0) / 2)


def test_negative_weights_rejected():
    with pytest.raises(ValueError):
        portfolio_returns(pd.DataFrame({"A": [0.01]}), {"A": -1})


def test_risk_metrics_are_finite():
    result = risk_metrics(pd.Series([0.01, -0.02, 0.015, -0.005]))
    assert np.isfinite(result["annualized_volatility"])
    assert result["historical_var"] >= 0
    assert result["historical_cvar"] >= 0


def test_invalid_prices_rejected():
    with pytest.raises(ValueError):
        validate_prices(pd.DataFrame({"A": [100, -1]}))
