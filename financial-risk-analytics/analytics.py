"""Portfolio analytics: returns, risk, drawdowns and historical VaR."""
from __future__ import annotations

import numpy as np
import pandas as pd


def validate_prices(prices: pd.DataFrame) -> pd.DataFrame:
    if prices.empty or prices.shape[1] == 0:
        raise ValueError("Price data must contain at least one asset and one row.")
    clean = prices.copy()
    clean.index = pd.to_datetime(clean.index, errors="coerce")
    clean = clean.loc[~clean.index.isna()].sort_index()
    clean = clean.apply(pd.to_numeric, errors="coerce")
    clean = clean.replace([np.inf, -np.inf], np.nan).dropna(how="all")
    clean = clean.loc[:, clean.notna().any()]
    if clean.empty or (clean <= 0).any().any():
        raise ValueError("Prices must be positive numeric values.")
    if clean.index.has_duplicates:
        clean = clean.groupby(level=0).last()
    return clean


def calculate_returns(prices: pd.DataFrame, method: str = "simple") -> pd.DataFrame:
    prices = validate_prices(prices)
    if method == "simple":
        result = prices.pct_change(fill_method=None)
    elif method == "log":
        result = np.log(prices / prices.shift(1))
    else:
        raise ValueError("method must be 'simple' or 'log'")
    return result.replace([np.inf, -np.inf], np.nan).dropna(how="all")


def portfolio_returns(returns: pd.DataFrame, weights: dict[str, float]) -> pd.Series:
    if not weights:
        raise ValueError("Provide at least one portfolio weight.")
    missing = set(weights) - set(returns.columns)
    if missing:
        raise ValueError(f"Unknown assets: {sorted(missing)}")
    w = pd.Series(weights, dtype=float)
    if not np.isfinite(w).all() or (w < 0).any():
        raise ValueError("Weights must be finite and non-negative.")
    if w.sum() <= 0:
        raise ValueError("Weights must sum to a positive value.")
    w = w / w.sum()
    return returns[w.index].fillna(0).mul(w, axis=1).sum(axis=1).rename("portfolio")


def risk_metrics(series: pd.Series, confidence: float = 0.95, periods: int = 252) -> dict[str, float]:
    x = pd.to_numeric(series, errors="coerce").dropna()
    if x.empty:
        raise ValueError("At least one valid return observation is required.")
    if not 0.5 < confidence < 1:
        raise ValueError("confidence must be between 0.5 and 1.")
    wealth = (1 + x).cumprod()
    drawdown = wealth / wealth.cummax() - 1
    threshold = float(x.quantile(1 - confidence))
    tail = x[x <= threshold]
    annual_vol = float(x.std(ddof=1) * np.sqrt(periods)) if len(x) > 1 else 0.0
    annual_return = float(wealth.iloc[-1] ** (periods / len(x)) - 1) if len(x) else 0.0
    return {
        "observations": int(len(x)),
        "annualized_return": annual_return,
        "annualized_volatility": annual_vol,
        "sharpe_ratio": float((x.mean() * periods) / (x.std(ddof=1) * np.sqrt(periods))) if len(x) > 1 and x.std(ddof=1) > 0 else 0.0,
        "historical_var": max(0.0, -threshold),
        "historical_cvar": max(0.0, -float(tail.mean())) if len(tail) else 0.0,
        "maximum_drawdown": float(drawdown.min()),
    }


def correlation_matrix(returns: pd.DataFrame) -> pd.DataFrame:
    return returns.corr(min_periods=2)
