import numpy as np
import pandas as pd

prices = pd.read_csv("dual_listing.csv", parse_dates=["date"]).set_index("date")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx = fx.reindex(prices.index)

# The London line's log discount to parity, in US dollars (two plc shares = one NV share).
discount = np.log(2 * prices["HOPL"] * fx["GBP"]) - np.log(prices["HONV"] * fx["EUR"])


def dickey_fuller_t(x):
    """Dickey-Fuller t with a constant (C8.5): reject a unit root at 5% below -2.86."""
    x = np.asarray(x, dtype=float)
    X = np.column_stack([np.ones(len(x) - 1), x[:-1]])
    dx = np.diff(x)
    coef = np.linalg.lstsq(X, dx, rcond=None)[0]
    resid = dx - X @ coef
    return coef[1] / np.sqrt(resid @ resid / (len(dx) - 2) * np.linalg.inv(X.T @ X)[1, 1])


print(f"Mean discount {discount.mean():.4f}; Dickey-Fuller t {dickey_fuller_t(discount):.2f}")
