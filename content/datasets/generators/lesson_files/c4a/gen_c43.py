"""C4.3 (Covariance, correlation and portfolio variance): the Okafor Family Trust's weights file and every figure the
lesson quotes.

Writes `okafor_weights.csv` (ticker, weight): the trust's 25 holdings across its EUR, GBP and USD accounts at the close
on 2026-10-30, valued in USD with that day's rates (holdings.csv market_value x usd_per_unit), as shares of the total.
Copies go to the lesson's files/ and to the apply and master challenges. Run with the sandbox interpreter.
"""
from pathlib import Path

import numpy as np
import pandas as pd

D = Path("/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/")
LESSON = Path("/Users/wiaanjvr/Documents/quant-training/content/lessons/C4/C4.3")

px = pd.read_csv(D / "market/prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv(D / "market/fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
sec = pd.read_csv(D / "market/securities.csv").set_index("ticker")
reg = pd.read_csv(D / "market/regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
hold = pd.read_csv(D / "market/holdings.csv")
acc = pd.read_csv(D / "market/accounts.csv")


def weights_for(client):
    h = hold.merge(acc[acc.client_id == client], on="account_id")
    usd = h.market_value * h.ticker.map(sec.currency).map(fx.loc["2026-10-30"])
    w = usd.groupby(h.ticker).sum()
    return (w / w.sum()).sort_index()


def usd_prices(tickers):
    return pd.DataFrame({t: px[t] * fx[sec.currency[t]] for t in tickers})


def vol(r, w, ppy=252):
    S = r.cov() * ppy
    v = w.reindex(r.columns).to_numpy()
    return float(np.sqrt(v @ S.to_numpy() @ v))


def avg_corr(r):
    C = r.corr().to_numpy()
    n = len(C)
    return float((C.sum() - n) / (n * (n - 1)))


if __name__ == "__main__":
    w = weights_for("C012")
    for folder in (LESSON / "files", LESSON / "apply/files", LESSON / "master/files"):
        folder.mkdir(parents=True, exist_ok=True)
        w.rename("weight").rename_axis("ticker").to_csv(folder / "okafor_weights.csv", float_format="%.10f")
    print("weights", len(w), "largest", w.sort_values().tail(3).round(4).to_dict(),
          "currencies", w.groupby(sec.currency.reindex(w.index)).sum().round(4).to_dict())
    p = usd_prices(w.index)
    r = p.pct_change().iloc[1:]
    wk = p.resample("W-FRI").last().pct_change().iloc[1:]
    mo = p.groupby([p.index.year, p.index.month]).tail(1).pct_change().iloc[1:]
    last = r.loc["2025-10-31":]
    rows = {"daily, 3 years": (r, 252), "daily, last year": (last, 252), "weekly, 3 years": (wk, 52), "monthly, 3 years": (mo, 12)}
    for k, (x, ppy) in rows.items():
        s = vol(x, w, ppy)
        print(f"{k:18s} vol {s:.4f}  n {len(x)}  se {s / np.sqrt(2 * (len(x) - 1)):.4f}")
    regime = reg.reindex(r.index)
    for g in ("calm", "bull", "bear", "high_volatility"):
        x = r[regime == g]
        print(f"regime {g:16s} n {len(x)} vol {vol(x, w):.4f} avg corr {avg_corr(x):.4f}")
    stress = r[regime.isin(["bear", "high_volatility"])]
    calm = r[regime == "calm"]
    print(f"stress n {len(stress)} vol {vol(stress, w):.4f} avg corr {avg_corr(stress):.4f};  full avg corr {avg_corr(r):.4f}")
    # sum of weighted vols (correlation one) and the diversification ratio
    sig = r.std() * np.sqrt(252)
    print(f"weighted sum of vols {float((w * sig).sum()):.4f}  diversification ratio {float((w * sig).sum()) / vol(r, w):.3f}")
    # stress correlations with full-period volatilities
    D_ = np.diag(sig.reindex(w.index).to_numpy())
    for name, x in (("calm", calm), ("stress", stress)):
        C = x[w.index].corr().to_numpy()
        v = w.to_numpy()
        print(f"full vols with {name} correlations: {np.sqrt(v @ D_ @ C @ D_ @ v):.4f}")
    # Fisher z: the two largest holdings, calm against stress
    a, b = w.sort_values().index[-2:]
    from scipy import stats
    out = {}
    for name, x in (("calm", calm), ("stress", stress)):
        rho = x[a].corr(x[b])
        n = len(x)
        z = np.arctanh(rho)
        lo, hi = np.tanh(z - 1.96 / np.sqrt(n - 3)), np.tanh(z + 1.96 / np.sqrt(n - 3))
        out[name] = (rho, n, z)
        print(f"{a}-{b} {name}: rho {rho:.4f} n {n} 95% CI ({lo:.4f}, {hi:.4f})")
    zdiff = (out["stress"][2] - out["calm"][2]) / np.sqrt(1 / (out["stress"][1] - 3) + 1 / (out["calm"][1] - 3))
    print(f"difference z {zdiff:.3f} two-sided p {2 * stats.norm.sf(abs(zdiff)):.4f}")
    # one example for the understand: two holdings
    print("names", {t: sec.name[t] for t in w.sort_values().index[-3:]})
