import numpy as np, pandas as pd
M = pd.read_csv("out/model_portfolios_daily.csv", parse_dates=["date"]).set_index("date")
A = pd.read_csv("out/asset_factors_daily.csv", parse_dates=["date"]).set_index("date")
idx = pd.read_csv("/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/market/index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
def ols(y, X, white=True):
    X = np.column_stack([np.ones(len(y)), X]); c = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ c
    inv = np.linalg.inv(X.T @ X); g = X * e[:, None]; se = np.sqrt(np.diag(inv @ (g.T @ g) @ inv))
    return c, se, 1 - e @ e / ((y - y.mean()) @ (y - y.mean()))
for name in M.columns:
    p = M[name].dropna()
    d = pd.concat([p.rename("p"), A, idx.rename("m")], axis=1).dropna()
    ep = (d.p - d.RF).to_numpy()
    c1, s1, r1 = ol = ols(ep, d[["EQUITY"]].to_numpy())
    c3, s3, r3 = ols(ep, d[["EQUITY", "BOND", "GOLD"]].to_numpy())
    print(f"{name:9s} n {len(d)} capm a {252*c1[0]:+.4f} ({252*s1[0]:.4f}) b {c1[1]:.3f} r2 {r1:.3f} | 3f a {252*c3[0]:+.4f} ({252*s3[0]:.4f}) t {c3[0]/s3[0]:+.2f} b {np.round(c3[1:],3)} r2 {r3:.4f}")
p = M["flagship"]; d = pd.concat([p.rename("p"), A, idx.rename("m")], axis=1).dropna()
act = d.p - d.m
print("arith active", 252 * act.mean(), "compound flag", (1 + d.p).prod() - 1, "idx", (1 + d.m).prod() - 1)
print("ann geo flag", (1 + d.p).prod() ** (252 / len(d)) - 1, "idx", (1 + d.m).prod() ** (252 / len(d)) - 1)
print("ann arith flag", 252 * d.p.mean(), "idx", 252 * d.m.mean(), "vol", d.p.std() * np.sqrt(252), d.m.std() * np.sqrt(252))
c3, s3, r3 = ols((d.p - d.RF).to_numpy(), d[["EQUITY", "BOND", "GOLD"]].to_numpy())
means = 252 * d[["EQUITY", "BOND", "GOLD"]].mean()
print("contributions", dict(zip(["EQUITY", "BOND", "GOLD"], np.round(c3[1:] * means.to_numpy(), 5))), "alpha", 252 * c3[0], "mean excess", 252 * (d.p - d.RF).mean())
print("factor means", means.round(4).to_dict())
# C4.B1 briefing: "three years, with a bear market in each of the first two" (regime runs and bear days per year)
reg = pd.read_csv("/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/market/regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
runs = (reg != reg.shift()).cumsum()
print("bear runs", [(g.index[0].date(), g.index[-1].date()) for _, g in reg.groupby(runs) if g.iloc[0] == "bear"])
for a, b in [("2023-11-01", "2024-10-31"), ("2024-11-01", "2025-10-31"), ("2025-11-01", "2026-10-30")]:
    print(a, b, "bear days", int((reg[a:b] == "bear").sum()))
