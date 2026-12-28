"""Historical-bootstrap Monte Carlo simulation for portfolio returns."""
from __future__ import annotations

import numpy as np
import pandas as pd


def monte_carlo_simulation(
    portfolio_daily_returns: pd.Series,
    horizon_days: int = 252,
    simulations: int = 10_000,
    initial_value: float = 10_000.0,
    seed: int | None = 42,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Resample observed daily portfolio returns to generate possible paths.

    Sampling whole daily portfolio returns preserves the empirical return
    distribution, including skew and fat tails, without assuming normality.
    """
    returns = pd.to_numeric(portfolio_daily_returns, errors="coerce").dropna().to_numpy(dtype=float)
    if returns.size < 2:
        raise ValueError("At least two valid historical portfolio returns are required.")
    if not np.isfinite(returns).all() or (returns <= -1).any():
        raise ValueError("Historical returns must be finite and greater than -100%.")
    if not isinstance(horizon_days, (int, np.integer)) or horizon_days < 1:
        raise ValueError("horizon_days must be a positive integer.")
    if not isinstance(simulations, (int, np.integer)) or simulations < 100:
        raise ValueError("simulations must be an integer of at least 100.")
    if not np.isfinite(initial_value) or initial_value <= 0:
        raise ValueError("initial_value must be a positive finite number.")

    rng = np.random.default_rng(seed)
    sampled = rng.choice(returns, size=(simulations, horizon_days), replace=True)
    paths = np.empty((simulations, horizon_days + 1), dtype=float)
    paths[:, 0] = initial_value
    paths[:, 1:] = initial_value * np.cumprod(1.0 + sampled, axis=1)

    path_frame = pd.DataFrame(paths, columns=[f"Day {i}" for i in range(horizon_days + 1)])
    terminal = paths[:, -1]
    terminal_returns = terminal / initial_value - 1.0
    metrics = {
        "mean_terminal_value": float(np.mean(terminal)),
        "median_terminal_value": float(np.median(terminal)),
        "p05_terminal_value": float(np.quantile(terminal, 0.05)),
        "p25_terminal_value": float(np.quantile(terminal, 0.25)),
        "p75_terminal_value": float(np.quantile(terminal, 0.75)),
        "p95_terminal_value": float(np.quantile(terminal, 0.95)),
        "probability_of_loss": float(np.mean(terminal < initial_value)),
        "mean_terminal_return": float(np.mean(terminal_returns)),
        "worst_terminal_return": float(np.min(terminal_returns)),
        "best_terminal_return": float(np.max(terminal_returns)),
    }
    return path_frame, metrics
