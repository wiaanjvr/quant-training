"""C4.7: Corvid Dynamic Equity Fund, daily NAV from its launch on 2024-05-22 to 2026-10-30.

A high-beta US equity fund: each day r = rf + beta (m - rf) + a + noise, with the firm's index as m and the USD 3M
yield / 252 as rf (same date). Noise is fatter-tailed and larger on big market days. The seed is the first one
(from 20261201 upwards) whose realised record matches the story: about 4% a year of arithmetic outperformance,
almost all of it explained by beta."""
import sys
import numpy as np, pandas as pd
D = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/"
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
idx = pd.read_csv(D + "market/index.csv", parse_dates=["date"]).set_index("date")["level"]
yc = pd.read_csv(D + "finance/yield_curves.csv", parse_dates=["date"])
rf = yc[(yc.currency == "USD") & (yc.tenor == "3M")].set_index("date")["yield"] / 252
m = idx.pct_change()
dates = idx.index[idx.index >= "2024-05-22"]
mm = m.reindex(dates[1:]).to_numpy(); ff = rf.reindex(dates[1:]).to_numpy()
BETA, ALPHA = 1.6, -0.004 / 252
scale = np.abs(mm) / np.abs(mm).mean()

def ols(y, x):
    X = np.column_stack([np.ones(len(x)), x]); c = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ c
    inv = np.linalg.inv(X.T @ X); S = (X * e[:, None]).T @ (X * e[:, None])
    return c, np.sqrt(np.diag(inv @ S @ inv)), np.sqrt(np.diag(e @ e / (len(y) - 2) * inv))

for seed in range(20261201, 20261201 + 5000):
    rng = np.random.default_rng(seed)
    noise = rng.standard_t(5, len(mm)) / np.sqrt(5 / 3) * 0.0030 * (0.55 + 0.45 * scale)
    r = ff + BETA * (mm - ff) + ALPHA + noise
    c, white, classical = ols(r - ff, mm - ff)
    out = 252 * (r - mm).mean()
    if 0.0397 <= out <= 0.0415 and -0.006 <= 252 * c[0] <= -0.001 and 1.55 <= c[1] <= 1.65 and white[1] / classical[1] > 1.15:
        break
print("seed", seed, "beta se ratio", white[1] / classical[1], "outperformance", out, "alpha", 252 * c[0], "white se", 252 * white[0], "classical", 252 * classical[0], "beta", c[1])
nav = 10.0 * np.concatenate([[1.0], np.cumprod(1 + r)])
pd.DataFrame({"date": dates.strftime("%Y-%m-%d"), "nav": np.round(nav, 4)}).to_csv(f"{OUT}/corvid_nav.csv", index=False)
