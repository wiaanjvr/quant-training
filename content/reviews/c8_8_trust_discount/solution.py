import numpy as np
import pandas as pd


def discount_reversion(nav, price):
    """Mean discount, AR(1) coefficient and half-life (in days) of a trust's discount to NAV."""
    both = pd.concat([nav, price], axis=1, join="inner").dropna().sort_index()
    d = (both.iloc[:, 1] / both.iloc[:, 0] - 1).to_numpy()
    X = np.column_stack([np.ones(len(d) - 1), d[:-1]])
    phi = np.linalg.lstsq(X, d[1:], rcond=None)[0][1]
    return {"mean_discount": float(d.mean()), "phi": float(phi), "half_life": float(np.log(0.5) / np.log(phi))}


funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
cpit = funds[funds["fund_id"] == "CPIT"].set_index("date")
result = discount_reversion(cpit["nav"], cpit["market_price"])
print(f"Mean discount {result['mean_discount']:.4f}, phi {result['phi']:.4f}, half-life {result['half_life']:.1f} days")
