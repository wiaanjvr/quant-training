"""C5.3 (Equal weighting and risk parity): every figure the lesson quotes. Asset classes MWEI, SGBE, KGLD (USD NAVs);
the 60 shares in USD (closes converted with the same day's usd_per_unit); C4.3's stress days (bear and
high_volatility). ERC and risk budgets by Newton's method on Spinu's convex problem; HRP as c5_definitions.md
section 4; long-only minimum variance by the exact active-set method."""
import numpy as np
import pandas as pd

from c5_common import D, erc, fund_returns, hrp, min_variance, risk_contributions

F = ["MWEI", "SGBE", "KGLD"]
r = fund_returns(F)
S = r.cov().to_numpy() * 252
w6040 = np.array([0.6, 0.4, 0.0])
print("60/40 shares", risk_contributions(w6040, S)[2].round(4), "vol", np.sqrt(w6040 @ S @ w6040))
iv = 1 / np.sqrt(np.diag(S)); iv /= iv.sum()
print("inverse vol", iv.round(4), "shares", risk_contributions(iv, S)[2].round(4))
e = erc(S)
print("ERC", e.round(4), "vol", np.sqrt(e @ S @ e), "shares", risk_contributions(e, S)[2].round(8))
print("equal weight shares", risk_contributions(np.ones(3) / 3, S)[2].round(4))
print("two-asset ERC MWEI/SGBE = inverse vol", erc(S[:2, :2]).round(4), (iv[:2] / iv[:2].sum()).round(4))
reg = pd.read_csv(D / "market/regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
stress = reg.reindex(r.index).isin(["bear", "high_volatility"]).to_numpy()
Ss = r[stress].cov().to_numpy() * 252
print("stress days", stress.sum(), "corr MWEI/SGBE stress", Ss[0, 1] / np.sqrt(Ss[0, 0] * Ss[1, 1]))
print("60/40 in stress", risk_contributions(w6040, Ss)[2].round(4), "vol", np.sqrt(w6040 @ Ss @ w6040))
print("ERC in stress", risk_contributions(e, Ss)[2].round(4), "vol", np.sqrt(e @ Ss @ e))
print("ERC estimated on stress days", erc(Ss).round(4))
b = np.array([0.5, 0.3, 0.2]); wb = erc(S, b)
print("budget 50/30/20", wb.round(4), risk_contributions(wb, S)[2].round(8))
print("HRP three funds", hrp(S).round(4))

# the sixty shares in USD
sec = pd.read_csv(D / "market/securities.csv").set_index("ticker")
px = pd.read_csv(D / "market/prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv(D / "market/fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
usd = px * fx[sec.loc[px.columns, "currency"]].to_numpy()
ret = usd.pct_change().iloc[1:]
split = 391
r1, r2 = ret.iloc[:split], ret.iloc[split:]
print("windows", r1.index[0].date(), r1.index[-1].date(), len(r1), r2.index[0].date(), r2.index[-1].date(), len(r2))
S1, S2 = r1.cov().to_numpy() * 252, r2.cov().to_numpy() * 252
n = S1.shape[0]
mv = min_variance(S1, np.ones((1, n)), np.array([1.0]), -np.eye(n), np.zeros(n))
ivs = 1 / np.sqrt(np.diag(S1)); ivs /= ivs.sum()
for name, w in [("equal", np.ones(n) / n), ("inverse_vol", ivs), ("erc", erc(S1)), ("hrp", hrp(S1)), ("min_variance", mv)]:
    print(f"{name:13s} in {np.sqrt(w @ S1 @ w):.4f} out {np.sqrt(w @ S2 @ w):.4f} N_eff {1 / (w ** 2).sum():.2f} "
          f"largest share {risk_contributions(w, S1)[2].max():.4f} held {(w > 1e-6).sum()} top {ret.columns[np.argmax(w)]} {w.max():.4f}")
