"""C6.2 (Maximum drawdown): every figure the lesson's prose and Explore insights quote, beyond those printed by
gen_c62.py (episodes) and c62_outlook_truth.py (the master's true distributions). Run with the sandbox interpreter."""
import numpy as np
import pandas as pd

V = "/Users/wiaanjvr/Documents/quant-training/content/lessons/C6/C6.2/files/model_values.csv"


def outlook(mu, sigma, years, paths=2000, seed=20261205):
    """Exactly the Explore playground's simulation."""
    rng = np.random.default_rng(seed)
    sim = rng.normal(mu / 252, sigma / np.sqrt(252), (paths, 252 * years))
    v = np.concatenate([np.ones((paths, 1)), np.cumprod(1 + sim, axis=1)], axis=1)
    mdd = (v / np.maximum.accumulate(v, axis=1) - 1).min(axis=1)
    return np.median(mdd), np.quantile(mdd, 0.10), (mdd <= -0.20).mean()


def deepest(values):
    dd = values / values.cummax() - 1
    trough = dd.idxmin()
    peak = values[:trough].idxmax()
    after = values[trough:]
    rec = after.index[after >= values[peak]]
    return dd.min(), peak.date(), trough.date(), rec[0].date() if len(rec) else None


df = pd.read_csv(V, parse_dates=["date"]).set_index("date")
for model in df.columns:
    v = df[model].dropna()
    r = v.pct_change().dropna()
    mu, sigma = r.mean() * 252, r.std() * np.sqrt(252)
    print(model, deepest(v), "mu", round(mu, 4), "sigma", round(sigma, 4), "SE(mu)", round(sigma / np.sqrt(len(r) / 252), 4))
    print("   explore outlook 3y:", [round(float(x), 4) for x in outlook(mu, sigma, 3)])
g = df["growth"]
r = g.pct_change().dropna()
mu, sigma = r.mean() * 252, r.std() * np.sqrt(252)
print("growth recovery gain", round(1 / (1 + deepest(g)[0]) - 1, 4))
print("mu=0:", [round(float(x), 4) for x in outlook(0.0, sigma, 3)])
print("mu=0.10:", [round(float(x), 4) for x in outlook(0.10, sigma, 3)])
print("10 years:", [round(float(x), 4) for x in outlook(mu, sigma, 10)])
print("current growth drawdown", round(float(g.iloc[-1] / g.cummax().iloc[-1] - 1), 4))
print("business days 2024-01-02 to 2025-09-26:", len(pd.bdate_range("2024-01-02", "2025-09-26")) - 1)
