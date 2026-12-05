"""B5.7 Robust statistics: every figure quoted in the lesson's prose, questions and debriefs.

Run with the sandbox interpreter: backend/sandbox/.venv/bin/python b5_7_figures.py
The feed is v1/market/exports/prices_feed_with_gaps.csv (12 tickers, 2025-11-17 to 2026-10-30) with its planted
defects (manifest: defects.prices_feed). Returns are daily simple returns of the closes as written, on the days
both closes exist (pct_change without filling); the clean comparison is v1/market/prices.csv on the same dates.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

D = Path(__file__).resolve().parents[3] / "v1" / "market"


def feed_returns():
    feed = pd.read_csv(D / "exports" / "prices_feed_with_gaps.csv", parse_dates=["date"])
    closes = feed.pivot(index="date", columns="ticker", values="close")
    return closes.pct_change(fill_method=None).iloc[1:]


def clean_returns(columns, start):
    prices = pd.read_csv(D / "prices.csv", parse_dates=["date"])
    closes = prices.pivot(index="date", columns="ticker", values="close")[columns]
    return closes.pct_change().loc[start:].iloc[1:]


def mad_scale(x):
    x = np.asarray(x, float)
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def huber_location(x, k=1.345, tol=1e-12):
    x = np.asarray(x, float)
    s = mad_scale(x)
    mu = np.median(x)
    for _ in range(500):
        u = (x - mu) / s
        w = np.minimum(1.0, k / np.maximum(np.abs(u), 1e-300))
        new = np.sum(w * x) / np.sum(w)
        if abs(new - mu) < tol * s:
            mu = new
            break
        mu = new
    return mu


def gk_correlation(x, y, scale=mad_scale):
    """Gnanadesikan-Kettenring: correlation from robust scales of the sum and difference of standardised series."""
    u, v = (x - np.median(x)) / scale(x), (y - np.median(y)) / scale(y)
    a, b = scale(u + v) ** 2, scale(u - v) ** 2
    return (a - b) / (a + b)


def ledoit_wolf(X):
    X = np.asarray(X, float)
    n, p = X.shape
    Xc = X - X.mean(axis=0)
    S = Xc.T @ Xc / n
    m = np.trace(S) / p
    d2 = np.sum((S - m * np.eye(p)) ** 2) / p
    b2bar = sum(np.sum((np.outer(x, x) - S) ** 2) for x in Xc) / n**2 / p
    b2 = min(b2bar, d2)
    delta = b2 / d2
    return delta * m * np.eye(p) + (1 - delta) * S, delta


def huber_regression(X, y, k=1.345, iters=500):
    X, y = np.asarray(X, float), np.asarray(y, float)
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(iters):
        r = y - X @ beta
        s = mad_scale(r)
        w = np.minimum(1.0, k * s / np.maximum(np.abs(r), 1e-300))
        new = np.linalg.lstsq(X * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)[0]
        if np.max(np.abs(new - beta)) < 1e-13:
            beta = new
            break
        beta = new
    return beta


if __name__ == "__main__":
    fr = feed_returns()
    cr = clean_returns(fr.columns, fr.index[0] - pd.Timedelta(days=1)).reindex(fr.index)
    print("feed days", len(fr), "returns per ticker (non-NaN)", fr.notna().sum().to_dict())
    for t in ("AMM", "SBT", "PNF", "NGB"):
        f, c = fr[t].dropna(), cr[t].dropna()
        print(f"{t}: feed vol {f.std() * np.sqrt(252):.3f} clean vol {c.std() * np.sqrt(252):.3f} | MAD vol feed {mad_scale(f) * np.sqrt(252):.3f} clean {mad_scale(c) * np.sqrt(252):.3f}"
              f" | mean feed {f.mean():.5f} clean {c.mean():.5f} median feed {f.median():.5f} huber feed {huber_location(f):.6f} clean {huber_location(c):.6f}"
              f" max |r| {f.abs().max():.3f}")
    pair = fr[["AMM", "GRB"]].dropna()
    cpair = cr.loc[pair.index, ["AMM", "GRB"]]
    print("AMM-GRB n", len(pair), "pearson feed", pair.corr().iloc[0, 1], "clean", cpair.corr().iloc[0, 1],
          "spearman feed", stats.spearmanr(pair.AMM, pair.GRB)[0], "clean", stats.spearmanr(cpair.AMM, cpair.GRB)[0],
          "gk feed", gk_correlation(pair.AMM.to_numpy(), pair.GRB.to_numpy()), "gk clean", gk_correlation(cpair.AMM.to_numpy(), cpair.GRB.to_numpy()))
    # average correlation of AMM with the other 11 in feed and clean
    print("AMM mean corr feed", fr.corr()["AMM"].drop("AMM").mean(), "clean", cr.corr()["AMM"].drop("AMM").mean())
    # a portfolio: equal weights in the 12, daily vol from the covariance
    w = np.full(12, 1 / 12)
    print("EW portfolio vol: feed cov", np.sqrt(w @ fr.cov().to_numpy() @ w * 252), "clean", np.sqrt(w @ cr.cov().to_numpy() @ w * 252))
    # Ledoit-Wolf on the 60 shares, last 40 days and full
    prices = pd.read_csv(D / "prices.csv", parse_dates=["date"])
    allr = prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
    for n in (40, 60, 120, 781):
        X = allr.iloc[-n:].to_numpy()
        S = np.cov(X, rowvar=False)
        lw, delta = ledoit_wolf(X)
        ev = np.linalg.eigvalsh(S)
        print(f"last {n} days: rank {np.linalg.matrix_rank(S)}, cond S {np.linalg.cond(S):.3g} (min eig {ev.min():.3g}), cond LW {np.linalg.cond(lw):.3g}, delta {delta:.4f}")
    # Huber regression: SBT on the index, feed vs clean
    idx = pd.read_csv(D / "index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
    for t in ("SBT", "AMM", "PNF"):
        both = pd.concat([fr[t], idx], axis=1, keys=["y", "m"]).dropna()
        cb = pd.concat([cr[t], idx], axis=1, keys=["y", "m"]).loc[both.index]
        X = np.column_stack([np.ones(len(both)), both.m])
        ols_f = np.linalg.lstsq(X, both.y, rcond=None)[0]
        ols_c = np.linalg.lstsq(X, cb.y, rcond=None)[0]
        hub_f = huber_regression(X, both.y.to_numpy())
        hub_c = huber_regression(X, cb.y.to_numpy())
        print(f"{t} beta: OLS feed {ols_f[1]:.3f} OLS clean {ols_c[1]:.3f} Huber feed {hub_f[1]:.3f} Huber clean {hub_c[1]:.3f} (n {len(both)})")
