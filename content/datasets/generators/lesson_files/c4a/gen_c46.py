"""C4.6 (Risk-adjusted performance): the two external managers and every figure the lesson quotes.

Writes `managers.csv` (date, wexcombe, linden): daily NAVs per unit, USD, net of each manager's fees, on the v1
calendar (2023-11-01 to 2026-10-30), built from index.csv's daily returns:
  Wexcombe Global Equity  r = 0.00036 + 1.20 r_m + e,  e ~ t(4), daily sd 0.0042, plus rare sharp losses
  Linden Defensive Equity r = 0.00012 + 0.55 r_m + e,  e ~ t(5), daily sd 0.0026
Seed 20261201. Copies go to the lesson's files/ and every challenge's files/. Run with the sandbox interpreter.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("/Users/wiaanjvr/Documents/quant-training/content")
D = ROOT / "datasets/v1/"
LESSON = ROOT / "lessons/C4/C4.6"


def build(seed=20261201):
    rng = np.random.default_rng(seed)
    idx = pd.read_csv(D / "market/index.csv", parse_dates=["date"]).set_index("date")["level"]
    rm = idx.pct_change().iloc[1:].to_numpy()
    n = len(rm)
    e1 = rng.standard_t(4, n) / np.sqrt(2) * 0.0042
    jumps = (rng.random(n) < 0.006) * rng.uniform(-0.035, -0.015, n)
    e2 = rng.standard_t(5, n) / np.sqrt(5 / 3) * 0.0026
    r1 = 0.00036 + 1.20 * rm + e1 + jumps
    r2 = 0.00012 + 0.55 * rm + e2
    nav = pd.DataFrame({"wexcombe": 100 * np.r_[1, np.cumprod(1 + r1)], "linden": 100 * np.r_[1, np.cumprod(1 + r2)]},
                       index=idx.index).round(4)
    return nav, idx


def ratios(r, rf, rb, rm_ex):
    e = r - rf
    sharpe = e.mean() / e.std(ddof=1) * np.sqrt(252)
    dd = np.sqrt(np.mean(np.minimum(e, 0) ** 2))
    sortino = e.mean() / dd * np.sqrt(252)
    beta = np.cov(e, rm_ex, ddof=1)[0, 1] / np.var(rm_ex, ddof=1)
    alpha = (e.mean() - beta * rm_ex.mean()) * 252
    a = r - rb
    te = a.std(ddof=1) * np.sqrt(252)
    ir = a.mean() / a.std(ddof=1) * np.sqrt(252) if a.std() > 0 else float("nan")
    n = len(r)
    sd = e.mean() / e.std(ddof=1)
    se = np.sqrt((1 + sd**2 / 2) / n) * np.sqrt(252)
    growth = np.cumprod(1 + r)
    mdd = (growth / np.maximum.accumulate(np.r_[1.0, growth])[1:] - 1).min()
    total = growth[-1] - 1
    return dict(total=total, annual=(1 + total) ** (252 / n) - 1, mean=r.mean() * 252, vol=r.std(ddof=1) * np.sqrt(252),
                sharpe=sharpe, sortino=sortino, beta=beta, alpha=alpha, treynor=e.mean() * 252 / beta, te=te, ir=ir,
                se=se, lo=sharpe - 1.96 * se, hi=sharpe + 1.96 * se, mdd=mdd, skew=pd.Series(r).skew())


if __name__ == "__main__":
    nav, idx = build()
    for folder in (LESSON / "files", LESSON / "implement/files", LESSON / "apply/files", LESSON / "master/files"):
        folder.mkdir(parents=True, exist_ok=True)
        nav.rename_axis("date").to_csv(folder / "managers.csv", float_format="%.4f")
    yc = pd.read_csv(D / "finance/yield_curves.csv", parse_dates=["date"])
    y = yc[(yc.currency == "USD") & (yc.tenor == "3M")].set_index("date")["yield"]
    r = nav.pct_change().iloc[1:]
    rb = idx.pct_change().iloc[1:]
    rf = (y / 252).reindex(r.index)
    rm_ex = (rb - rf).to_numpy()
    out = {}
    for m in ("wexcombe", "linden"):
        out[m] = ratios(r[m].to_numpy(), rf.to_numpy(), rb.to_numpy(), rm_ex)
    out["index"] = ratios(rb.to_numpy(), rf.to_numpy(), rb.to_numpy(), rm_ex)
    print(pd.DataFrame(out).round(4).to_string())
    print("tracking difference", {m: round((1 + r[m]).prod() - (1 + rb).prod(), 4) for m in ("wexcombe", "linden")})
    ea, eb = (r["wexcombe"] - rf).to_numpy(), (r["linden"] - rf).to_numpy()
    n = len(ea)
    sa, sb = ea.mean() / ea.std(ddof=1), eb.mean() / eb.std(ddof=1)
    rho = np.corrcoef(ea, eb)[0, 1]
    var = (2 - 2 * rho + 0.5 * (sa**2 + sb**2 - 2 * sa * sb * rho**2)) / n
    z = (sa - sb) / np.sqrt(var)
    from scipy import stats
    print(f"rho {rho:.3f}  daily SR {sa:.4f} {sb:.4f}  z {z:.3f}  p {2 * stats.norm.sf(abs(z)):.3f}  "
          f"annual diff {np.sqrt(252) * (sa - sb):.3f} se {np.sqrt(252 * var):.3f}")
    # paired circular block bootstrap of the difference and of each Sharpe
    rng = np.random.default_rng(20270110)
    k = -(-n // 21)
    diffs, sh_a, sh_b = [], [], []
    for _ in range(5000):
        ii = ((rng.integers(0, n, k)[:, None] + np.arange(21)) % n).ravel()[:n]
        xa, xb = ea[ii], eb[ii]
        a_, b_ = xa.mean() / xa.std(ddof=1) * np.sqrt(252), xb.mean() / xb.std(ddof=1) * np.sqrt(252)
        diffs.append(a_ - b_); sh_a.append(a_); sh_b.append(b_)
    print("bootstrap CI wexcombe", np.quantile(sh_a, [0.025, 0.975]).round(3), "linden", np.quantile(sh_b, [0.025, 0.975]).round(3),
          "diff", np.quantile(diffs, [0.025, 0.975]).round(3), "boot se diff", round(np.std(diffs, ddof=1), 3),
          "share diff>0", round(np.mean(np.array(diffs) > 0), 3))
    print("years", round(n / 252, 3), "n", n, "rf mean", round(rf.mean() * 252, 4))

    # Long-run quantiles of the circular block bootstrap (21-day blocks) of each manager's annual Sharpe ratio, for the
    # Apply challenge's sampled check: 100,000 resamples in chunks.
    rng = np.random.default_rng(20270111)
    for name, e in (("wexcombe", ea), ("linden", eb)):
        vals = []
        for _ in range(50):
            starts = rng.integers(0, n, (2000, k))
            ii = ((starts[:, :, None] + np.arange(21)) % n).reshape(2000, -1)[:, :n]
            x = e[ii]
            vals.append(x.mean(axis=1) / x.std(axis=1, ddof=1) * np.sqrt(252))
        vals = np.concatenate(vals)
        lo, hi = np.quantile(vals, [0.025, 0.975])
        dens = [np.mean(np.abs(vals - q) < 0.02) / 0.04 for q in (lo, hi)]
        print(f"{name}: long-run 95% bootstrap interval ({lo:.4f}, {hi:.4f}); densities at the ends {dens[0]:.3f} {dens[1]:.3f}")

    # The Explore's last-year window (returns dated from 2025-10-31): both Sharpe ratios, their standard error, and the
    # gap with Memmel's standard error.
    last = r.index >= "2025-10-31"
    la, lb = ea[last], eb[last]
    m = len(la)
    da, db = la.mean() / la.std(ddof=1), lb.mean() / lb.std(ddof=1)
    rho_l = np.corrcoef(la, lb)[0, 1]
    var_l = (2 - 2 * rho_l + 0.5 * (da**2 + db**2 - 2 * da * db * rho_l**2)) / m
    print(f"last year: n {m} Sharpe wexcombe {da * np.sqrt(252):.3f} linden {db * np.sqrt(252):.3f} "
          f"se {np.sqrt(252 * (1 + da**2 / 2) / m):.3f}; gap {np.sqrt(252) * (da - db):.3f} se {np.sqrt(252 * var_l):.3f} "
          f"({(da - db) / np.sqrt(var_l):.2f} standard errors)")
