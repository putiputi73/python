"""Generate reproducible synthetic Kenyan retail transactions."""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
OUTPUT = Path(__file__).parent / "data" / "retail_transactions.csv"

def generate_transactions(n: int = 5000, seed: int = SEED) -> pd.DataFrame:
    if n <= 0:
        raise ValueError("n must be a positive integer")

    rng = np.random.default_rng(seed)
    dates = pd.date_range("2024-01-01", "2025-12-31", freq="D")
    branches = {
        "Nairobi CBD": "Nairobi",
        "Westlands": "Nairobi",
        "Mombasa": "Mombasa",
        "Kisumu": "Kisumu",
        "Nakuru": "Nakuru",
        "Eldoret": "Uasin Gishu",
        "Thika": "Kiambu",
        "Nyeri": "Nyeri",
    }
    products = {
        "Electronics": [("USB Cable", 450, 220), ("Headphones", 1800, 950), ("Power Bank", 3200, 2050)],
        "Home": [("Kettle", 2400, 1450), ("Blender", 5200, 3400), ("LED Bulb", 350, 150)],
        "Grocery": [("Cooking Oil 1L", 320, 255), ("Rice 2kg", 480, 365), ("Tea 500g", 410, 290)],
        "Personal Care": [("Body Lotion", 650, 390), ("Toothpaste", 180, 105), ("Shampoo", 520, 315)],
    }
    categories = list(products)
    category_weights = [0.25, 0.22, 0.33, 0.20]
    rows = []

    for i in range(n):
        category = rng.choice(categories, p=category_weights)
        product, base_price, base_cost = products[category][int(rng.integers(0, 3))]
        branch = str(rng.choice(list(branches)))
        date = pd.Timestamp(rng.choice(dates))
        units = int(rng.choice([1, 2, 3, 4, 5], p=[.48, .27, .14, .08, .03]))
        seasonal = 1.12 if date.month in (11, 12) else 1.0
        price = round(base_price * seasonal * rng.uniform(.94, 1.06), 2)
        cost = round(base_cost * rng.uniform(.97, 1.03), 2)
        rows.append({
            "transaction_id": f"TXN-{i + 1:06d}",
            "date": date,
            "branch": branch,
            "county": branches[branch],
            "category": category,
            "product": product,
            "units": units,
            "unit_price_kes": price,
            "unit_cost_kes": cost,
            "payment_method": str(rng.choice(["M-Pesa", "Cash", "Card", "Bank Transfer"], p=[.58, .23, .14, .05])),
            "customer_segment": str(rng.choice(["Walk-in", "Loyalty", "Wholesale"], p=[.56, .34, .10])),
        })

    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    df["revenue_kes"] = (df["units"] * df["unit_price_kes"]).round(2)
    df["cost_kes"] = (df["units"] * df["unit_cost_kes"]).round(2)
    df["gross_profit_kes"] = (df["revenue_kes"] - df["cost_kes"]).round(2)
    return df

if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    data = generate_transactions()
    data.to_csv(OUTPUT, index=False)
    print(f"Created {len(data):,} rows at {OUTPUT}")
