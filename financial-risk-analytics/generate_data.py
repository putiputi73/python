"""Create reproducible illustrative daily price data."""
from pathlib import Path
import numpy as np
import pandas as pd


def generate_prices(days: int = 756, seed: int = 42) -> pd.DataFrame:
    if days < 30:
        raise ValueError("days must be at least 30")
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)
    assets = {
        "Kenya_Equity_Illustrative": (0.00035, 0.014),
        "Global_Equity_Illustrative": (0.00045, 0.012),
        "Bond_Index_Illustrative": (0.00012, 0.004),
        "Gold_Illustrative": (0.00018, 0.009),
    }
    common = rng.normal(0, 0.003, days)
    prices = {}
    for name, (mu, sigma) in assets.items():
        shocks = rng.normal(mu, sigma, days) + common * 0.35
        prices[name] = 100 * np.exp(np.cumsum(shocks))
    return pd.DataFrame(prices, index=dates).rename_axis("date")


if __name__ == "__main__":
    out = Path(__file__).parent / "data" / "sample_prices.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    generate_prices().to_csv(out)
    print(f"Wrote illustrative data to {out}")
