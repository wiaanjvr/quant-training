"""Reference fixed-income library for C7.1 to C7.5 (module C7, first author).

Written independently of the player-facing solutions, and used to compute every figure in the prose, the
question keys and the purpose-built files. Run from the repository root with the sandbox interpreter:

    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/c7a/ref.py

This file is the module C7 definitions sheet (as c2a/ref.py is for C2). Conventions fixed for C7.1 to C7.5,
which C7.6 to C7.10, C7.P1 and C7.B1 reuse:

  * Bonds (C7.1). Coupons are paid `f` times a year on the maturity date's day of the month, stepping back from
    maturity by 12 / f months; payment dates are not adjusted for weekends. The firm prices for settlement on
    the price date (bonds.csv). Accrued interest is ACT/ACT within the coupon period:
    w = days(settle, next coupon) / days(previous coupon, next coupon), accrued = 100 c / f (1 - w). The k-th
    remaining flow (k = 0, 1, ...) is w + k periods away, t_k = (w + k) / f years; yields compound f times a
    year (2 for USD, GBP, ZAR; 1 for EUR). A coupon falling on the settlement date has been paid.
    Other day counts appear only in the custodian reconciliation: 30/360 (US bond basis) and ACT/365 fixed.
  * Duration (C7.2), in years, against the bond's own yield compounded f times a year, on the dirty price:
    D_mac = sum t PV / P; D_mod = D_mac / (1 + y/f) = -P'(y) / P; C = sum t (t + 1/f) PV / (1 + y/f)^2 / P.
    DV01 is money lost per 1 bp (0.0001) rise in yield, positive for a long bond: D_mod * dirty value * 0.0001.
    Approximation: dP / P ~ -D_mod dy + C dy^2 / 2. Portfolio figures are value-weighted (dirty values).
  * Rate-shock scenario (C7.2): v1/environments/rate_shock_market.csv, 2024-08-07 (row 200, start of the
    shock) to 2024-11-06 (row 265, its end): per currency the change in the 2Y and 10Y yields; a bond with
    T years to maturity moves by the 2Y change if T <= 2, the 10Y change if T >= 10, linearly between.
  * Curves (C7.3). Quotes from yield_curves.csv: 3M and 6M are money-market simple yields at t = 0.25 and 0.5,
    DF = 1 / (1 + y tau) with tau = t * 365 / basis (basis 360 USD, EUR; 365 GBP, ZAR). 1Y, 2Y, 5Y, 10Y, 30Y
    are par yields with coupons f times a year. Par yields are interpolated linearly in maturity onto the
    coupon grid k / f (k = 1 .. 30 f; for f = 2 the 0.5 point is the 6M money-market factor) and bootstrapped
    in closed form: DF(T) = (1 - c/f * sum_{earlier grid} DF) / (1 + c/f). Between and beyond grid points,
    discount factors are interpolated log-linearly (piecewise-flat forwards; DF(0) = 1; the last segment's
    forward extends past 30 years). Zero and forward rates are continuously compounded:
    z(t) = -ln DF(t) / t, f(t1, t2) = ln(DF(t1) / DF(t2)) / (t2 - t1). Bonds price off the curve at
    sum CF_k DF(t_k), t_k as above.
  * Key-rate durations (C7.3): one per quote (3M, 6M, 1Y, 2Y, 5Y, 10Y, 30Y). Bump that one quote by +-1 bp,
    rebuild the whole curve (the linear par interpolation spreads the bump as a triangle between neighbouring
    pillars), reprice: KRD = -(P_up - P_down) / (2 P 0.0001). Their sum is the duration to a parallel shift of
    every quote, close to but not equal to the bond's own modified duration.
  * Curve shape (C7.3): slope = 10Y - 3M; "normal" above +25 bp, "inverted" below -25 bp, otherwise "flat".
  * Credit (C7.4). Z-spread s: a constant continuously compounded spread added to the government zero curve of
    the same currency, dirty = sum CF_k DF(t_k) exp(-s t_k). Spread duration = -(1/P) dP/ds = sum t PV / P
    (years), spread DV01 = spread duration * dirty value * 0.0001. Hazard model: constant hazard lambda,
    survival S(t) = exp(-lambda t); default in (t_{k-1}, t_k] (t_{-1} = 0) pays recovery R * 100 at t_k;
    discounted on the government curve; R = 0.40 unless stated. Credit triangle lambda ~ s / (1 - R);
    probability of default within T years 1 - exp(-lambda T). These are risk-neutral, not real-world, rates.
  * Forwards (C7.5). Cost of carry with continuously compounded rates: F = S exp((r + u - q) T). A money-market
    yield y over a term with year fraction tau becomes r = ln(1 + y tau) / T. FX forwards by covered interest
    parity with simple money-market rates on each currency's own day count, as in C1.6:
    F = S (1 + r_Q tau_Q) / (1 + r_B tau_B), S in units of Q per one B; the two forms agree exactly once the
    rates are converted. Value of a long forward struck at K: (F_t - K) discounted at the quote currency's rate
    to delivery. Futures settle daily at the settlement price (C1.8); basis = spot - futures, zero at expiry; a
    hedge lifted before expiry locks in F_0 + basis at the close.
"""
from __future__ import annotations

import math
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq

ROOT = "content/datasets/v1"
SETTLE = "2026-10-30"


def months_before(day: str, months: int) -> str:
    d = date.fromisoformat(day)
    m, y = d.month - months, d.year
    while m < 1:
        m += 12
        y -= 1
    return date(y, m, d.day).isoformat()


def days(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def schedule(maturity: str, settle: str, f: int) -> tuple[list[str], str]:
    """Remaining coupon dates (after settle, to maturity) and the previous coupon date."""
    step = 12 // f
    out = [maturity]
    while months_before(out[-1], step) > settle:
        out.append(months_before(out[-1], step))
    out.reverse()
    return out, months_before(out[0], step)


def bond_flows(coupon: float, f: int, maturity: str, settle: str):
    """(t in years, cash flows per 100, w, accrued)."""
    dates, prev = schedule(maturity, settle, f)
    w = days(settle, dates[0]) / days(prev, dates[0])
    n = len(dates)
    k = np.arange(n)
    t = (w + k) / f
    cf = np.full(n, 100 * coupon / f)
    cf[-1] += 100
    accrued = 100 * coupon / f * (1 - w)
    return t, cf, w, accrued


def dirty_from_yield(y, t, cf, f):
    return float(np.sum(cf * (1 + y / f) ** (-f * t)))


def ytm_from_dirty(dirty, t, cf, f):
    return brentq(lambda y: dirty_from_yield(y, t, cf, f) - dirty, -0.5 * f + 1e-9, 5.0, xtol=1e-14, rtol=1e-14, maxiter=500)


def risk(y, t, cf, f):
    pv = cf * (1 + y / f) ** (-f * t)
    p = pv.sum()
    mac = float((t * pv).sum() / p)
    mod = mac / (1 + y / f)
    conv = float((t * (t + 1 / f) * pv).sum() / p / (1 + y / f) ** 2)
    return p, mac, mod, conv


def load_bonds():
    return pd.read_csv(f"{ROOT}/finance/bonds.csv", dtype={"ticker": str})


def bond_table(settle=SETTLE):
    b = load_bonds()
    rows = []
    for r in b.itertuples():
        t, cf, w, acc = bond_flows(r.coupon_rate, r.coupons_per_year, r.maturity_date, settle)
        dirty = r.clean_price + acc
        y = ytm_from_dirty(dirty, t, cf, r.coupons_per_year)
        p, mac, mod, conv = risk(y, t, cf, r.coupons_per_year)
        rows.append(dict(bond_id=r.bond_id, currency=r.currency, kind=r.kind, rating=r.rating, coupon=r.coupon_rate,
                         f=r.coupons_per_year, maturity=r.maturity_date, clean=r.clean_price, accrued=acc, dirty=dirty,
                         ytm=y, mac=mac, mod=mod, conv=conv, n=len(t), w=w))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- curves
TENORS = {"3M": 0.25, "6M": 0.5, "1Y": 1.0, "2Y": 2.0, "5Y": 5.0, "10Y": 10.0, "30Y": 30.0}
BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
FREQ = {"USD": 2, "GBP": 2, "ZAR": 2, "EUR": 1}


def curve_quotes(currency: str, day: str = SETTLE) -> dict[str, float]:
    c = pd.read_csv(f"{ROOT}/finance/yield_curves.csv")
    c = c[(c.currency == currency) & (c.date == day)]
    return {r.tenor: r.yield_ for r in c.rename(columns={"yield": "yield_"}).itertuples()}


def bootstrap(quotes: dict[str, float], currency: str):
    """Discount factors on the grid {0.25, 0.5} U {1/f, 2/f, ..., 30}: (times, dfs)."""
    f = FREQ[currency]
    basis = BASIS[currency]
    times, dfs = [], []
    for tenor in ("3M", "6M"):
        t = TENORS[tenor]
        tau = t * 365 / basis
        times.append(t)
        dfs.append(1 / (1 + quotes[tenor] * tau))
    par_t = np.array([TENORS[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")])
    par_y = np.array([quotes[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")])
    known = {round(t, 10): d for t, d in zip(times, dfs)}
    for k in range(1, 30 * f + 1):
        T = k / f
        if T < 1 - 1e-12:
            continue  # for f = 2 the 0.5 coupon date is the 6M money-market factor
        c = float(np.interp(T, par_t, par_y))
        s = sum(known[round(j / f, 10)] for j in range(1, k))
        known[round(T, 10)] = (1 - c / f * s) / (1 + c / f)
    ts = np.array(sorted(known))
    return ts, np.array([known[t] for t in ts])


def zero_rates(ts, dfs):
    return -np.log(dfs) / ts


def discount(ts, dfs, t):
    """Log-linear interpolation of discount factors (flat forwards), DF(0) = 1, last forward extended."""
    t = np.asarray(t, dtype=float)
    xs = np.concatenate([[0.0], ts])
    ls = np.concatenate([[0.0], np.log(dfs)])
    inside = np.interp(t, xs, ls)
    last_fwd = (ls[-2] - ls[-1]) / (xs[-1] - xs[-2])
    beyond = ls[-1] - last_fwd * (t - xs[-1])
    return np.exp(np.where(t > xs[-1], beyond, inside))


def curve_for(currency, day=SETTLE):
    q = curve_quotes(currency, day)
    return bootstrap(q, currency)


if __name__ == "__main__":
    tab = bond_table()
    pd.set_option("display.width", 220)
    print(tab.to_string())
