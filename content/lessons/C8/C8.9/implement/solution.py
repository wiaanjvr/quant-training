import numpy as np
import pandas as pd


def parity_discount(hopl, honv, gbp_usd, eur_usd, ratio=2.0):
    """Log discount of the London line to parity, in US dollars, on the dates all four series have."""
    both = pd.concat([hopl, honv, gbp_usd, eur_usd], axis=1, join="inner").dropna().sort_index()
    london = ratio * both.iloc[:, 0] * both.iloc[:, 2]
    amsterdam = both.iloc[:, 1] * both.iloc[:, 3]
    return np.log(london) - np.log(amsterdam)


def stationarity(discount):
    """Dickey-Fuller regression with a constant on the discount: its t, phi = 1 + gamma, the half-life and the mean."""
    x = np.asarray(discount, dtype=float)
    dx, lag = np.diff(x), x[:-1]
    X = np.column_stack([np.ones(len(lag)), lag])
    coef = np.linalg.lstsq(X, dx, rcond=None)[0]
    resid = dx - X @ coef
    s2 = resid @ resid / (len(dx) - 2)
    se = np.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1])
    phi = 1 + coef[1]
    half = float(np.log(0.5) / np.log(phi)) if 0 < phi < 1 else (float("inf") if phi >= 1 else float("nan"))
    return {"df_t": float(coef[1] / se), "phi": float(phi), "half_life": half, "mean": float(x.mean())}


def zscores(discount, window=126):
    """Trailing z-score: (value - mean of the last `window` values) / their sd, dated by the last day of the window."""
    mean = discount.rolling(window).mean()
    sd = discount.rolling(window).std()
    return ((discount - mean) / sd).iloc[window - 1:]


prices = pd.read_csv("dual_listing.csv", parse_dates=["date"]).set_index("date")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
discount = parity_discount(prices["HOPL"], prices["HONV"], fx["GBP"], fx["EUR"])
result = stationarity(discount)
print(f"Mean discount {result['mean']:.4f}; Dickey-Fuller t {result['df_t']:.2f} (5% critical value -2.86); "
      f"phi {result['phi']:.4f}, half-life {result['half_life']:.1f} days")
z = zscores(discount)
print(f"126-day z-score: lowest {z.min():.2f} on {z.idxmin().date()}, highest {z.max():.2f} on {z.idxmax().date()}")
