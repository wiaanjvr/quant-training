"""B5.10 Survival analysis: every figure quoted in the lesson's prose, questions and debriefs.

Run with the sandbox interpreter: backend/sandbox/.venv/bin/python b5_10_figures.py
Data: v1/screening/screening.db. Durations in years of 365.25 days. The database holds companies listed at any time
from 2021-01-01 (its first day) to 2026-10-30 (its last); a company delisted before 2021 is not in it.
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

DB = Path(__file__).resolve().parents[3] / "v1" / "screening" / "screening.db"
START, END = pd.Timestamp("2021-01-01"), pd.Timestamp("2026-10-30")
LANDMARK = pd.Timestamp("2023-06-30")


def companies():
    with sqlite3.connect(DB) as con:
        return pd.read_sql("SELECT * FROM companies", con, parse_dates=["listed_on", "delisted_on"])


def km(t, e, entry=None):
    t, e = np.asarray(t, float), np.asarray(e, bool)
    entry = np.zeros_like(t) if entry is None else np.asarray(entry, float)
    rows, S, g = [], 1.0, 0.0
    for u in np.unique(t[e]):
        n = int(((entry < u) & (t >= u)).sum())
        d = int(((t == u) & e).sum())
        S *= 1 - d / n
        g += d / (n * (n - d)) if n > d else np.inf
        rows.append((u, n, d, S, S * np.sqrt(g)))
    return pd.DataFrame(rows, columns=["time", "at_risk", "events", "survival", "se"]).set_index("time")


def at(table, when):
    sub = table[table.index <= when]
    return (1.0, 0.0) if sub.empty else (sub["survival"].iloc[-1], sub["se"].iloc[-1])


def logrank(t, e, g):
    t, e = np.asarray(t, float), np.asarray(e, bool)
    g = np.asarray(g)
    levels = list(pd.unique(g))
    k = len(levels)
    O = np.zeros(k); E = np.zeros(k); V = np.zeros((k, k))
    for u in np.unique(t[e]):
        r = t >= u
        n = r.sum(); d = ((t == u) & e).sum()
        nj = np.array([(r & (g == lv)).sum() for lv in levels])
        dj = np.array([((t == u) & e & (g == lv)).sum() for lv in levels])
        O += dj; E += d * nj / n
        if n > 1:
            V += d * (n - d) / (n - 1) * (np.diag(nj / n) - np.outer(nj, nj) / n**2)
    diff = (O - E)[:-1]
    chi2 = float(diff @ np.linalg.solve(V[:-1, :-1], diff))
    return chi2, float(stats.chi2.sf(chi2, k - 1)), dict(zip(levels, O)), dict(zip(levels, E))


def landmark_cohort(L=LANDMARK):
    c = companies()
    with sqlite3.connect(DB) as con:
        f = pd.read_sql("SELECT company_id, period_end, published_on, net_income_m FROM filings", con, parse_dates=["period_end", "published_on"])
        p = pd.read_sql("SELECT company_id, date, close FROM prices", con, parse_dates=["date"])
    alive = c[(c.listed_on <= L) & (c.delisted_on.isna() | (c.delisted_on > L))].copy()
    known = f[f.published_on <= L].sort_values(["company_id", "period_end", "published_on"])
    latest = known.groupby("company_id").tail(1).set_index("company_id")
    alive["net_income"] = alive.company_id.map(latest.net_income_m)
    alive["loss"] = alive["net_income"] < 0
    pl = p[p.date <= L].sort_values("date").groupby("company_id").tail(1).set_index("company_id")
    p0 = p[p.date <= L - pd.Timedelta(days=365)].sort_values("date").groupby("company_id").tail(1).set_index("company_id")
    alive["price_change"] = alive.company_id.map(pl.close) / alive.company_id.map(p0.close) - 1
    alive["years"] = (alive.delisted_on.fillna(END) - L).dt.days / 365.25
    alive["delisted"] = alive.delisted_on.notna()
    return alive


def cox(t, e, X):
    t, e = np.asarray(t, float), np.asarray(e, bool)
    X = np.asarray(X, float).reshape(len(t), -1)
    times = np.unique(t[e])

    def parts(b):
        eta = X @ b
        w = np.exp(eta)
        ll, grad, H = 0.0, np.zeros(X.shape[1]), np.zeros((X.shape[1],) * 2)
        for u in times:
            r = t >= u
            dd = (t == u) & e
            d = dd.sum()
            s0 = w[r].sum(); s1 = (w[r, None] * X[r]).sum(0); s2 = (w[r, None, None] * X[r, :, None] * X[r, None, :]).sum(0)
            ll += eta[dd].sum() - d * np.log(s0)
            grad += X[dd].sum(0) - d * s1 / s0
            H -= d * (s2 / s0 - np.outer(s1, s1) / s0**2)
        return ll, grad, H

    b = np.zeros(X.shape[1])
    ll, g, H = parts(b)
    for _ in range(100):
        step = -np.linalg.solve(H, g)
        scale = 1.0
        while True:   # step halving keeps every Newton step uphill
            trial = parts(b + scale * step)
            if np.isfinite(trial[0]) and trial[0] >= ll - 1e-12:
                break
            scale /= 2
        b = b + scale * step
        ll, g, H = trial
        if np.max(np.abs(scale * step)) < 1e-12:
            break
    ll, g, H = parts(b)
    se = np.sqrt(np.diag(np.linalg.inv(-H)))
    return b, se, ll


if __name__ == "__main__":
    c = companies()
    event = c.delisted_on.notna().to_numpy()
    age_exit = ((c.delisted_on.fillna(END) - c.listed_on).dt.days / 365.25).to_numpy()
    age_entry = ((c.listed_on.clip(lower=START) - c.listed_on).dt.days / 365.25).to_numpy()
    print("companies", len(c), "delisted", event.sum(), "listed before 2021", (c.listed_on < START).sum(),
          "oldest listing", c.listed_on.min().date(), "max age", age_exit.max())
    naive, right = km(age_exit, event), km(age_exit, event, age_entry)
    for a in (5, 10, 25, 50):
        print(f"age {a}: naive {at(naive, a)[0]:.4f} (se {at(naive, a)[1]:.4f})  delayed entry {at(right, a)[0]:.4f} (se {at(right, a)[1]:.4f})")
    print("risk set at age 10: naive", int((age_exit >= 10).sum()), "delayed", int(((age_entry < 10) & (age_exit >= 10)).sum()))
    # No delisting is recorded before 2022-03-08 (build_screening.py draws delisting dates from 2022-03-01 only). If the
    # database did not record delistings before March 2022, each company enters observation on 1 March 2022 instead.
    MARCH_2022 = pd.Timestamp("2022-03-01")
    print("first delisting", c.delisted_on.min().date(), "delisted before March 2022:", int((c.delisted_on < MARCH_2022).sum()))
    age_entry_2022 = ((c.listed_on.clip(lower=MARCH_2022) - c.listed_on).dt.days / 365.25).to_numpy()
    late = km(age_exit, event, age_entry_2022)
    for a in (10, 25, 50):
        print(f"age {a}: entry on 1 March 2022 {at(late, a)[0]:.4f} (se {at(late, a)[1]:.4f})")
    a = landmark_cohort()
    t, e = a.years.to_numpy(), a.delisted.to_numpy()
    print(f"landmark {LANDMARK.date()}: cohort {len(a)}, delisted {e.sum()}, follow-up {t.max():.4f} y, loss-makers {a.loss.sum()}, no net income known {a.net_income.isna().sum()}, no 12m price {a.price_change.isna().sum()}")
    for flag in (True, False):
        sub = a[a.loss == flag]
        tab = km(sub.years, sub.delisted)
        print(f"   loss={flag}: n {len(sub)} events {sub.delisted.sum()} S(1) {at(tab, 1)[0]:.4f} S(3) {at(tab, 3)[0]:.4f} (se {at(tab, 3)[1]:.4f})")
    chi, p, O, E = logrank(t, e, a.loss.to_numpy())
    print(f"log-rank loss: chi2 {chi:.3f} p {p:.3g} O {O} E {E}")
    chi, p, O, E = logrank(t, e, a.sector.to_numpy())
    print(f"log-rank sector (10 groups): chi2 {chi:.3f} p {p:.4f}")
    ok = a.price_change.notna()
    X = np.column_stack([a.loss[ok].astype(float), np.log1p(a.price_change[ok])])
    b, se, ll = cox(t[ok], e[ok], X)
    print(f"cox (n {ok.sum()}, events {e[ok].sum()}): b {b}, se {se}, HR {np.exp(b)}, z {b / se}, loglik {ll:.4f}")
    b1, se1, _ = cox(t, e, a.loss.astype(float).to_numpy())
    print(f"cox loss only: b {b1}, se {se1}, HR {np.exp(b1)}")
    b1s, _, ll1s = cox(t[ok], e[ok], a.loss[ok].astype(float).to_numpy())
    print(f"cox loss only on the {ok.sum()} with a price change: HR {np.exp(b1s)}, LR for adding the price {2 * (ll - ll1s):.3f}")
    # HR for a 50% fall: exp(b * log(0.5))
    print("HR of a 50% fall vs flat:", np.exp(b[1] * np.log(0.5)))
