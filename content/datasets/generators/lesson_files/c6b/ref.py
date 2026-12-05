"""Independent reference library for C6.6 to C6.B1 (module C6, second author).

Written separately from the player-facing solutions and used for every figure in the prose, the question keys and the
purpose-built files. Run from the repository root with the sandbox interpreter:

    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/c6b/<script>.py

Conventions: docs/briefs/c6_definitions.md sections 11 to 17 (and sections 1 to 10 of the first author).
"""
from __future__ import annotations

import math
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[5]
V1 = ROOT / "content" / "datasets" / "v1"
OUT = Path(__file__).resolve().parent
AS_OF = "2026-10-30"
SPREADS = ROOT / "content" / "datasets" / "lessons" / "C6" / "spreads.csv"   # gen_spreads.py


# ------------------------------------------------------------------ data
def prices(long=False):
    p = pd.read_csv(V1 / "market" / "prices.csv", parse_dates=["date"])
    return p if long else p.pivot(index="date", columns="ticker", values="close")


def volumes():
    p = pd.read_csv(V1 / "market" / "prices.csv", parse_dates=["date"])
    return p.pivot(index="date", columns="ticker", values="volume")


def usd_per_unit():
    fx = pd.read_csv(V1 / "market" / "fx_rates.csv", parse_dates=["date"])
    u = fx.pivot(index="date", columns="currency", values="usd_per_unit")
    u["USD"] = 1.0
    return u


def nav():
    f = pd.read_csv(V1 / "finance" / "fund_prices.csv", parse_dates=["date"])
    return f.pivot(index="date", columns="fund_id", values="nav")


def securities():
    return pd.read_csv(V1 / "market" / "securities.csv").set_index("ticker")


def curves():
    return pd.read_csv(V1 / "finance" / "yield_curves.csv", parse_dates=["date"])


def asset_factors():
    path = ROOT / "content" / "lessons" / "C4" / "C4.B1" / "part2" / "files" / "asset_factors_daily.csv"
    return pd.read_csv(path, parse_dates=["date"]).set_index("date")


def client_positions(client):
    h = pd.read_csv(V1 / "market" / "holdings.csv").merge(pd.read_csv(V1 / "market" / "accounts.csv"), on="account_id")
    h = h[h["client_id"] == client]
    return h.groupby(["ticker", "currency"], as_index=False)["quantity"].sum()


def environment(name):
    p = pd.read_parquet(V1 / "environments" / f"{name}_prices.parquet")
    p["date"] = pd.to_datetime(p["date"])
    return p


def environment_market(name):
    return pd.read_csv(V1 / "environments" / f"{name}_market.csv", parse_dates=["date"]).set_index("date")


def in_base(local_prices, currencies, base, fx=None):
    """Each column's price in the base currency, row by row: price x usd_per_unit[ccy] / usd_per_unit[base]."""
    fx = usd_per_unit() if fx is None else fx
    fx = fx.reindex(local_prices.index)
    return pd.DataFrame({t: local_prices[t] * fx[c] / fx[base] for t, c in currencies.items()})


# ------------------------------------------------------------------ C6.6 factor model and attribution
def ols(y, X):
    """Intercept first. Returns (coefficients, residuals)."""
    D = np.column_stack([np.ones(len(y)), X])
    coef = np.linalg.solve(D.T @ D, D.T @ y)
    return coef, y - D @ coef


def factor_model(returns, factors):
    data = pd.concat([returns, factors], axis=1, join="inner").dropna()
    R, F = data[returns.columns].to_numpy(float), data[factors.columns].to_numpy(float)
    loadings, specific = {}, {}
    for j, name in enumerate(returns.columns):
        coef, e = ols(R[:, j], F)
        loadings[name] = coef[1:]
        specific[name] = e.var(ddof=1) * 252
    B = pd.DataFrame(loadings, index=factors.columns).T
    Sf = pd.DataFrame(np.cov(F, rowvar=False, ddof=1) * 252, index=factors.columns, columns=factors.columns)
    d = pd.Series(specific)
    total = pd.Series(R.var(axis=0, ddof=1) * 252, index=returns.columns)
    return {"loadings": B, "factor_cov": Sf, "specific": d, "r_squared": 1 - d / total, "dates": len(data)}


def model_cov(m):
    B, Sf, d = m["loadings"].to_numpy(), m["factor_cov"].to_numpy(), m["specific"].to_numpy()
    names = m["loadings"].index
    return pd.DataFrame(B @ Sf @ B.T + np.diag(d), index=names, columns=names)


def attribution(weights, cov):
    w = weights.reindex(cov.index).fillna(0.0).to_numpy(float)
    S = cov.to_numpy(float)
    sigma = math.sqrt(w @ S @ w)
    mcr = S @ w / sigma
    comp = w * mcr
    return pd.DataFrame({"weight": w, "marginal": mcr, "component": comp, "share": comp / sigma}, index=cov.index), sigma


def factor_attribution(weights, m):
    w = weights.reindex(m["loadings"].index).fillna(0.0).to_numpy(float)
    B, Sf, d = m["loadings"].to_numpy(), m["factor_cov"].to_numpy(), m["specific"].to_numpy()
    bp = B.T @ w
    sigma = math.sqrt(bp @ Sf @ bp + (w ** 2 * d).sum())
    comps = list(bp * (Sf @ bp) / sigma) + [(w ** 2 * d).sum() / sigma]
    return pd.Series(comps, index=list(m["loadings"].columns) + ["specific"]), sigma, pd.Series(bp, index=m["loadings"].columns)


def bumped_marginal(weights, cov, name, h=1e-6):
    w = weights.reindex(cov.index).fillna(0.0)
    s0 = math.sqrt(w @ cov @ w)
    w2 = w.copy()
    w2[name] += h
    return (math.sqrt(w2 @ cov @ w2) - s0) / h


# ------------------------------------------------------------------ C6.3 / C6.5 pieces reused by P1 and B1
def hist_var(r, c):
    return float(-np.quantile(np.asarray(r, float), 1 - c))


def hist_es(r, c):
    r = np.asarray(r, float)
    q = np.quantile(r, 1 - c)
    return float(-r[r <= q].mean())


def param_var(r, c, h=1):
    return float(stats.norm.ppf(c) * np.std(np.asarray(r, float), ddof=1) * math.sqrt(h))


# ------------------------------------------------------------------ C6.8 bonds (C1.5's conventions, written independently)
def _shift_months(d: date, months: int) -> date:
    m = d.month - 1 + months
    return date(d.year + m // 12, m % 12 + 1, d.day)


def coupon_schedule(maturity: str, settle: str, f: int):
    """Remaining coupon dates after settle (a coupon on the settle date has been paid) and the previous coupon date."""
    mat, s = date.fromisoformat(maturity), date.fromisoformat(str(settle)[:10])
    step = 12 // f
    dates = [mat]
    while _shift_months(dates[-1], -step) > s:
        dates.append(_shift_months(dates[-1], -step))
    dates.reverse()
    return dates, _shift_months(dates[0], -step), s


def bond_cashflows(coupon, f, maturity, settle):
    dates, prev, s = coupon_schedule(maturity, settle, f)
    w = (dates[0] - s).days / (dates[0] - prev).days
    t = (w + np.arange(len(dates))) / f
    cf = np.full(len(dates), 100 * coupon / f)
    cf[-1] += 100
    return t, cf, w, 100 * coupon / f * (1 - w)


def dirty_at(y, t, cf, f):
    return float(np.sum(cf * (1 + y / f) ** (-f * t)))


def bond_analytics(coupon, f, maturity, clean, settle):
    t, cf, w, accrued = bond_cashflows(coupon, f, maturity, settle)
    dirty = clean + accrued
    y = brentq(lambda v: dirty_at(v, t, cf, f) - dirty, -0.9 * f, 2.0, xtol=1e-15, rtol=1e-15, maxiter=500)
    pv = cf * (1 + y / f) ** (-f * t)
    mod = float(np.sum(t * pv) / dirty / (1 + y / f))
    conv = float(np.sum(t * (t + 1 / f) * pv) / dirty / (1 + y / f) ** 2)
    return {"accrued": accrued, "dirty": dirty, "ytm": y, "duration": mod, "convexity": conv, "maturity": float(t[-1]),
            "t": t, "cf": cf}


PAR_TENORS = {"1Y": 1.0, "2Y": 2.0, "5Y": 5.0, "10Y": 10.0, "30Y": 30.0}


def par_yield(curves_on_day, currency, T):
    c = curves_on_day[curves_on_day["currency"] == currency].set_index("tenor")["yield"]
    xs = [PAR_TENORS[k] for k in PAR_TENORS]
    return float(np.interp(T, xs, [c[k] for k in PAR_TENORS]))


def bonds():
    return pd.read_csv(V1 / "finance" / "bonds.csv", dtype={"ticker": str})


RATING_PD = {"AAA": 0.0001, "A": 0.0006, "BBB": 0.0018, "BB": 0.0080, "B": 0.0350}


# ------------------------------------------------------------------ C6.9 stress testing
LIBRARY = {  # the firm's crisis library: each environment's deepest index fall, peak close to trough close
    "bear": ("2023-11-08", "2026-02-10"),
    "high_volatility": ("2024-03-25", "2024-09-25"),
    "regime_change": ("2025-05-15", "2026-07-16"),
    "rate_shock": ("2024-08-21", "2025-01-08"),
    "liquidity_crisis": ("2024-10-30", "2024-12-23"),
}


def index_returns():
    return pd.read_csv(V1 / "market" / "index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().iloc[1:]


def betas(local_returns, market):
    out = {}
    for name in local_returns.columns:
        d = pd.concat([local_returns[name], market], axis=1).dropna().to_numpy()
        out[name] = np.cov(d[:, 0], d[:, 1], ddof=1)[0, 1] / np.var(d[:, 1], ddof=1)
    return pd.Series(out)


def rate_shock_dy(T, dy2, dy10):
    """C7a's rule: the 2Y change up to 2 years, the 10Y change from 10 years, linear in maturity between."""
    return float(np.interp(T, [2.0, 10.0], [dy2, dy10]))


def gold():
    c = pd.read_csv(V1 / "finance" / "commodities.csv", parse_dates=["date"])
    return c[c["commodity"] == "gold"].set_index("date")["price_usd"]


def reverse_stress(s, cov, loss):
    s = np.asarray(s, float)
    S = np.asarray(cov, float)
    var = s @ S @ s
    x = -loss * S @ s / var
    k = loss / math.sqrt(var)
    return x, k, float(stats.norm.sf(k))


def repair(C, floor=1e-6):
    vals, vecs = np.linalg.eigh(np.asarray(C, float))
    B = vecs @ np.diag(np.maximum(vals, floor)) @ vecs.T
    d = np.sqrt(np.diag(B))
    return B / np.outer(d, d)
