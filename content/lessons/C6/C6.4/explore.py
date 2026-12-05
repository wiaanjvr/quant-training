# Explore: the Kaltenbach Family Office's shares and its structured note, simulated together. Nothing here is graded.
import numpy as np
import pandas as pd

n = 200_000          # scenarios
seed = 20261212
dist = "normal"      # "normal" or "t" (5 degrees of freedom, shared across assets)
h = 21               # business days to the note's maturity

returns = pd.read_csv("kaltenbach_returns.csv", parse_dates=["date"]).set_index("date")
positions = pd.read_csv("kaltenbach_positions.csv").set_index("ticker")["value_eur"]
cov = returns.cov()                                   # daily sample covariance, EUR returns
values = positions.reindex(cov.index).fillna(0.0)     # FNM is a risk factor the family does not hold directly
note = {"notional": 2_000_000, "price": 1.035, "spot_ratio": 28.62 / 35.00, "coupon": 0.09, "barrier": 0.75}

rng = np.random.default_rng(seed)
z = rng.standard_normal((n, len(cov))) @ np.linalg.cholesky(cov.to_numpy()).T
if dist == "t":
    z = z * np.sqrt(3 / 5) / np.sqrt(rng.chisquare(5, (n, 1)) / 5)
R = np.sqrt(h) * z
shares = R @ values.to_numpy()
ratio = note["spot_ratio"] * (1 + R[:, cov.index.get_loc("FNM")])
payoff = note["coupon"] + np.where(ratio >= note["barrier"], 1.0, ratio)
note_pnl = note["notional"] * (payoff - note["price"])
total = shares + note_pnl

print(f"{dist}, {n:,} scenarios, seed {seed}; barrier breached in {np.mean(ratio < note['barrier']):.1%}")
for c in (0.95, 0.99):
    a = 1 - c
    s = np.sqrt(a * (1 - a) / n)
    se = (np.quantile(total, a + s) - np.quantile(total, a - s)) / 2
    print(f"1-month {c:.0%} VaR, EUR: shares {-np.quantile(shares, a):,.0f}, note {-np.quantile(note_pnl, a):,.0f}, "
          f"everything {-np.quantile(total, a):,.0f} (standard error about {se:,.0f})")
