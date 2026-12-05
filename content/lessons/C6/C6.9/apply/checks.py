import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

POS = pd.read_csv("iyer_positions.csv")
CLOSES = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
FXL = pd.read_csv("fx_rates.csv", parse_dates=["date"])
USD = FXL.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
BONDS = pd.read_csv("bonds.csv").set_index("bond_id")
NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
CURVES = pd.read_csv("yield_curves.csv", parse_dates=["date"])
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna()
FIELDS = {k: "number" for k in ("value", "bear_pnl", "turn_pnl", "rate_shock_pnl", "rate_shock_bonds", "equity_per_pct", "dv01",
                                 "crash_pnl", "crash_linear", "reverse_equity", "k_quarter", "k_year", "k_quarter_stress")}
CCY = POS.set_index("holding")["currency"]
KIND = POS.set_index("holding")["kind"]
LAST = pd.Timestamp("2026-10-30")


def flows(c, f, maturity, settle="2026-10-30"):
    mat, s = pd.Timestamp(maturity), pd.Timestamp(settle)
    k, dates = 0, []
    while (d := mat - pd.DateOffset(months=12 // f * k)) > s:
        dates.append(d)
        k += 1
    dates = dates[::-1]
    w = (dates[0] - s).days / (dates[0] - d).days
    t = np.array([(w + i) / f for i in range(len(dates))])
    cf = np.full(len(dates), 100 * c / f)
    cf[-1] += 100
    return t, cf, w


def bond(h):
    b = BONDS.loc[h]
    f = int(b.coupons_per_year)
    t, cf, w = flows(b.coupon_rate, f, b.maturity_date)
    dirty = b.clean_price + 100 * b.coupon_rate / f * (1 - w)
    price = lambda y: float((cf / (1 + y / f) ** (f * t)).sum())  # noqa: E731
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if price(mid) > dirty else (lo, mid)
    y = (lo + hi) / 2
    pv = cf / (1 + y / f) ** (f * t)
    return {"dirty": dirty, "D": float((t * pv).sum() / dirty / (1 + y / f)), "T": float(t[-1]), "rating": b.rating,
            "change": lambda dy: price(y + dy) / dirty - 1}


RISK = {h: bond(h) for h in KIND[KIND == "bond"].index}
VALUES = pd.Series({h: (q * CLOSES.at[LAST, h] * USD.at[LAST, c] if k == "share" else
                        q * RISK[h]["dirty"] / 100 if k == "bond" else q * NAV.at[LAST, h])
                    for h, k, c, q in POS[["holding", "kind", "currency", "quantity"]].itertuples(index=False)})
TOTAL = float(VALUES.sum())
SHARES = list(KIND[KIND == "share"].index)


def ref_replay(values, currencies, prices, start, end, base):
    """Loop over holdings, looking up each close and each rate."""
    p = prices.copy()
    p["date"] = pd.to_datetime(p["date"])
    a = p[p["date"] == pd.Timestamp(start)].set_index("ticker")["close"]
    b = p[p["date"] == pd.Timestamp(end)].set_index("ticker")["close"]
    total = 0.0
    for h, v in values.items():
        if h not in a.index:
            continue
        c = currencies[h]
        x = (USD.at[pd.Timestamp(end), c] / USD.at[pd.Timestamp(end), base]) / (USD.at[pd.Timestamp(start), c] / USD.at[pd.Timestamp(start), base]) - 1
        total += v * ((b[h] / a[h]) * (1 + x) - 1)
    return total


def betas():
    out = {}
    for h in SHARES:
        d = pd.concat([CLOSES[h].pct_change(), INDEX], axis=1).dropna().to_numpy()
        out[h] = np.polyfit(d[:, 1], d[:, 0], 1)[0]
    return pd.Series(out)


BETA = betas()
S_EQ = float((VALUES[SHARES] * BETA).sum())
DV01 = sum(r["D"] * VALUES[h] * 1e-4 for h, r in RISK.items())
SENS = np.array([S_EQ, -DV01 * 1e4, VALUES[CCY == "GBP"].sum(), VALUES["KGLD"]])


@check("A replay on today's holdings", concept="risk.historical_scenarios",
       feedback="Every holding in the price table moves by its end close over its start close, compounded with its currency's "
       "move against the base over the same dates (usd_per_unit of the currency over that of the base); the rest are held.")
def replay(s):
    env = pd.read_parquet("regime_change_prices.parquet")
    got = s.call("library_replay", VALUES, CCY, env, FXL, "2025-05-15", "2026-07-16", "USD")
    expect.close(float(got), ref_replay(VALUES, CCY, env, "2025-05-15", "2026-07-16", "USD"), rel=1e-9,
                 what="library_replay(iyer, ..., regime_change, '2025-05-15', '2026-07-16', 'USD')")


@check("Another base currency and window", category="edge", concept="risk.historical_scenarios",
       feedback="For a sterling investor every currency's move is measured against the pound, the dollar's included; a "
       "holding in the base currency has no currency move.")
def other_base(s):
    env = pd.read_parquet("bear_prices.parquet")
    values = pd.Series({"BWS": 400_000.0, "ALD": 300_000.0, "HLD": 200_000.0, "GILT FUND": 500_000.0})
    ccy = pd.Series({"BWS": "GBP", "ALD": "USD", "HLD": "EUR", "GILT FUND": "GBP"})
    got = s.call("library_replay", values, ccy, env, FXL, "2024-06-03", "2025-03-14", "GBP")
    expect.close(float(got), ref_replay(values, ccy, env, "2024-06-03", "2025-03-14", "GBP"), rel=1e-9,
                 what="library_replay(a sterling book, ..., bear, '2024-06-03', '2025-03-14', 'GBP')")


@check("FINDINGS: the library", concept="risk.historical_scenarios",
       feedback="Values today (shares at the close times the rate, bonds at dirty value, KGLD at NAV). In the rate shock, each "
       "bond's yield moves by the 2-year change up to 2 years, the 10-year from 10, linear between, and is repriced in full.")
def library(s):
    found = s.findings(FIELDS)
    expect.close(found["value"], TOTAL, kind="money", what='FINDINGS["value"]')
    for key, env, a, b in (("bear_pnl", "bear", "2023-11-08", "2026-02-10"), ("turn_pnl", "regime_change", "2025-05-15", "2026-07-16")):
        expect.close(found[key], ref_replay(VALUES, CCY, pd.read_parquet(f"{env}_prices.parquet"), a, b, "USD") / TOTAL, rel=1e-8,
                     what=f'FINDINGS["{key}"]')
    m = pd.read_csv("rate_shock_market.csv", parse_dates=["date"]).set_index("date")
    d2 = m.at[pd.Timestamp("2025-01-08"), "yield_usd_2y"] - m.at[pd.Timestamp("2024-08-21"), "yield_usd_2y"]
    d10 = m.at[pd.Timestamp("2025-01-08"), "yield_usd_10y"] - m.at[pd.Timestamp("2024-08-21"), "yield_usd_10y"]
    bonds = sum(VALUES[h] * r["change"](d2 + (d10 - d2) * min(max((r["T"] - 2) / 8, 0), 1)) for h, r in RISK.items())
    shares = ref_replay(VALUES, CCY, pd.read_parquet("rate_shock_prices.parquet"), "2024-08-21", "2025-01-08", "USD")
    expect.close(found["rate_shock_bonds"], bonds, rel=1e-6, what='FINDINGS["rate_shock_bonds"]')
    expect.close(found["rate_shock_pnl"], (shares + bonds) / TOTAL, rel=1e-7, what='FINDINGS["rate_shock_pnl"]')


@check("FINDINGS: sensitivities and the crash", concept="risk.sensitivity_analysis",
       feedback="Equity: sum of value x beta x 0.01. DV01: duration x value x 0.0001, added. The crash repriced: shares "
       "V((1 + beta x -0.35)(1 + x) - 1) with x = -0.15 for sterling shares; bonds at ytm - 0.01 plus 0.025 (BBB) or 0.06 "
       "(B); gold +15%. The linear version multiplies the sensitivities by the moves.")
def crash(s):
    found = s.findings(FIELDS)
    expect.close(found["equity_per_pct"], S_EQ * 0.01, rel=1e-8, what='FINDINGS["equity_per_pct"]')
    expect.close(found["dv01"], DV01, rel=1e-6, what='FINDINGS["dv01"]')
    spread = {"AAA": 0.0, "BBB": 0.025, "B": 0.06}
    full = (sum(VALUES[h] * ((1 - 0.35 * BETA[h]) * (0.85 if CCY[h] == "GBP" else 1.0) - 1) for h in SHARES)
            + sum(VALUES[h] * r["change"](-0.01 + spread[r["rating"]]) for h, r in RISK.items()) + 0.15 * VALUES["KGLD"])
    linear = (-0.35 * S_EQ - 0.15 * SENS[2] + 0.15 * SENS[3]
              - sum(r["D"] * VALUES[h] * (-0.01 + spread[r["rating"]]) for h, r in RISK.items()))
    expect.close(found["crash_pnl"], full / TOTAL, rel=1e-6, what='FINDINGS["crash_pnl"]')
    expect.close(found["crash_linear"], linear / TOTAL, rel=1e-6, what='FINDINGS["crash_linear"]')


@check("FINDINGS: what it would take to lose a third", concept="risk.reverse_stress",
       feedback="Sensitivities [sum(V beta), -sum(D V), sterling shares' value, KGLD's value] in dollars per unit move; the "
       "covariance of the four daily factor moves on common dates times the horizon; x* = -L S s / (s' S s) and "
       "k = L / sqrt(s' S s) with L a third of the value. The stressed k keeps the bear and high-volatility days only.")
def reverse(s):
    found = s.findings(FIELDS)
    ten = CURVES[(CURVES["currency"] == "USD") & (CURVES["tenor"] == "10Y")].set_index("date")["yield"]
    gold = pd.read_csv("commodities.csv", parse_dates=["date"])
    gold = gold[gold["commodity"] == "gold"].set_index("date")["price_usd"]
    F = pd.concat([INDEX, ten.diff(), USD["GBP"].pct_change(), gold.pct_change()], axis=1).dropna()
    reg = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"].reindex(F.index)
    L = TOTAL / 3
    for key, data, h in (("k_quarter", F, 63), ("k_year", F, 252), ("k_quarter_stress", F[reg.isin(["bear", "high_volatility"])], 63)):
        S = np.cov(data.to_numpy(), rowvar=False) * h
        expect.close(found[key], L / math.sqrt(SENS @ S @ SENS), rel=1e-6, what=f'FINDINGS["{key}"]')
    S = np.cov(F.to_numpy(), rowvar=False) * 63
    expect.close(found["reverse_equity"], -L * (S @ SENS)[0] / (SENS @ S @ SENS), rel=1e-6, what='FINDINGS["reverse_equity"]')


@check("The note for the trustees", concept="risk.hypothetical_scenarios",
       feedback="report.md needs Method, Results and Limitations (at least 15 words each); Results must state the turn "
       "and crash P&Ls, written from the computed values.")
def note(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=15)
    s.expect_figures_reported({"the turn's P&L": found["turn_pnl"], "the crash P&L": found["crash_pnl"]})


@check("Nothing it is given changes", category="quality", concept="port.correlation_instability",
       feedback="Pivot and compute on copies; the values, currencies, prices and rates must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("library_replay", VALUES.copy(), CCY.copy(), pd.read_parquet("bear_prices.parquet"), FXL.copy(),
                         "2023-11-08", "2026-02-10", "USD")
