import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

POS = pd.read_csv("bekker_positions.csv")
BOOK = POS.set_index("holding")
PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
CLOSES = PRICES.pivot(index="date", columns="ticker", values="close")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
USD = FX.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna()
FIELDS = {"turn_pnl": "number", "rand_crisis_pnl": "number", "wrw_days": "number", "bond_expected_loss": "number",
          "dollar_exposure": "number", "k_third_year": "number", "recommendation": "text"}
LAST = pd.Timestamp("2026-10-30")
ZAR = USD.div(USD["ZAR"], axis=0)
VALUES = pd.Series({h: (BOOK.at[h, "custodian_value"] if k == "bond" else
                        BOOK.at[h, "quantity"] * (CLOSES.at[LAST, h] if k == "share" else NAV.at[LAST, h]) * ZAR.at[LAST, BOOK.at[h, "currency"]])
                    for h, k in BOOK["kind"].items()})
TOTAL = float(VALUES.sum())
SHARES = list(BOOK.index[BOOK["kind"] == "share"])


def ref_replay(values, currencies, history, start, end, base):
    h = history.copy()
    h["date"] = pd.to_datetime(h["date"])
    a, b = pd.Timestamp(start), pd.Timestamp(end)
    pa, pb = h[h["date"] == a].set_index("ticker")["close"], h[h["date"] == b].set_index("ticker")["close"]
    rate = USD.div(USD[base], axis=0)
    return sum(v * ((pb[t] / pa[t]) * (rate.at[b, currencies[t]] / rate.at[a, currencies[t]]) - 1)
               for t, v in values.items() if t in pa.index)


def beta(t):
    d = pd.concat([INDEX, CLOSES[t].pct_change()], axis=1).dropna().to_numpy()
    return np.polyfit(d[:, 0], d[:, 1], 1)[0]


@check("The turn on today's holdings", concept="risk.hypothetical_scenarios",
       feedback="Each priced holding moves by its closes' ratio over the window, compounded with its currency's move against "
       "the base between the same dates; the bond and the fund, which the history does not price, are held.")
def turn(s):
    env = pd.read_parquet("regime_change_prices.parquet")
    got = s.call("replay", VALUES, BOOK["currency"], env, FX, "2025-05-15", "2026-07-16", "ZAR")
    ref = ref_replay(VALUES, BOOK["currency"], env, "2025-05-15", "2026-07-16", "ZAR")
    expect.close(float(got), ref, rel=1e-9, what="replay(trust, ..., regime_change, '2025-05-15', '2026-07-16', 'ZAR')")
    f = s.findings(FIELDS)
    expect.close(f["turn_pnl"], ref / TOTAL, rel=1e-8, what='FINDINGS["turn_pnl"]')


@check("FINDINGS: the rand crisis, the exit and the bond", concept="risk.sensitivity_analysis",
       feedback="Shares: V((1 - 0.20 beta)(1 + x) - 1) with x = 0.25 for dollar shares; the bond repriced at its yield + 0.03; "
       "gold V(1.10 x 1.25 - 1). Days: ceil(quantity / (0.2 x the 20-day mean volume)). Expected loss: PD(BB) x (dirty value "
       "- 40% of face).")
def crisis(s):
    f = s.findings(FIELDS)
    from datetime import date
    b = pd.read_csv("bonds.csv").set_index("bond_id").loc["VHB050"]
    mat, settle = pd.Timestamp(b.maturity_date), pd.Timestamp("2026-10-30")
    k, ds = 0, []
    while (d := mat - pd.DateOffset(months=6 * k)) > settle:
        ds.append(d)
        k += 1
    ds = ds[::-1]
    w = (ds[0] - settle).days / (ds[0] - d).days
    t = np.array([(w + i) / 2 for i in range(len(ds))])
    cf = np.full(len(ds), 100 * b.coupon_rate / 2)
    cf[-1] += 100
    dirty = b.clean_price + 100 * b.coupon_rate / 2 * (1 - w)
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if (cf / (1 + mid / 2) ** (2 * t)).sum() > dirty else (lo, mid)
    y = (lo + hi) / 2
    change = (cf / (1 + (y + 0.03) / 2) ** (2 * t)).sum() / dirty - 1
    pnl = (sum(VALUES[h] * ((1 - 0.20 * beta(h)) * (1.25 if BOOK.at[h, "currency"] == "USD" else 1.0) - 1) for h in SHARES)
           + VALUES["VHB050"] * change + VALUES["KGLD"] * (1.10 * 1.25 - 1))
    expect.close(f["rand_crisis_pnl"], pnl / TOTAL, rel=1e-6, what='FINDINGS["rand_crisis_pnl"]')
    vol = PRICES[PRICES["ticker"] == "WRW"].sort_values("date")["volume"].to_numpy()[-20:]
    expect.equal(int(f["wrw_days"]), math.ceil(BOOK.at["WRW", "quantity"] / (0.2 * vol.mean())), what='FINDINGS["wrw_days"]')
    expect.close(f["bond_expected_loss"], 0.008 * (BOOK.at["VHB050", "custodian_value"] - 0.4 * BOOK.at["VHB050", "quantity"]),
                 rel=1e-9, what='FINDINGS["bond_expected_loss"]')


@check("FINDINGS: the currency and a third", concept="risk.reverse_stress",
       feedback="The dollar weight is the dollar holdings' value over the total. k = (V / 3) / sqrt(s' S s) with s = [sum of "
       "value x beta over the shares, the dollar holdings' value] and S the daily covariance of the index's return and the "
       "dollar's rand price's return, x 252.")
def third(s):
    f = s.findings(FIELDS)
    usd_value = sum(VALUES[h] for h in VALUES.index if BOOK.at[h, "currency"] == "USD")
    expect.close(f["dollar_exposure"], usd_value / TOTAL, rel=1e-9, what='FINDINGS["dollar_exposure"]')
    F = pd.concat([INDEX, (USD["USD"] / USD["ZAR"]).pct_change()], axis=1).dropna().to_numpy()
    sv = np.array([sum(VALUES[h] * beta(h) for h in SHARES), usd_value])
    k = (TOTAL / 3) / math.sqrt(sv @ (np.cov(F, rowvar=False) * 252) @ sv)
    expect.close(f["k_third_year"], k, rel=1e-6, what='FINDINGS["k_third_year"]')


@check("report.md: six sections", concept="risk.single_stock",
       feedback="Your code must write report.md with Summary, Three markets, The record, Stress and liquidity, "
       "Recommendation and Limitations, each at least 20 words.")
def sections(s):
    s.report(["Summary", "Three markets", "The record", "Stress and liquidity", "Recommendation", "Limitations"], min_words=20)


@check("report.md states the figures the code computed", concept="risk.liquidity_horizon",
       feedback="Write each figure from the computed value: the stressed 1-day 99% historical VaR, the exceedances, the "
       "turn's P&L, Windrush Water's days and the distance to a third.")
def figures(s):
    f = s.findings(FIELDS)
    reg = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
    br = pd.read_csv("bond_returns.csv", parse_dates=["date"]).set_index("date")
    cols = {h: (br[h] if BOOK.at[h, "kind"] == "bond" else
                ((CLOSES[h] if BOOK.at[h, "kind"] == "share" else NAV[h]) * ZAR[BOOK.at[h, "currency"]]).pct_change()) for h in BOOK.index}
    R = pd.DataFrame(cols).dropna()
    r = R @ (VALUES / TOTAL).reindex(R.columns)
    st = r[reg.reindex(r.index).isin(["bear", "high_volatility"])]
    x = r.to_numpy()
    fc = np.array([-np.quantile(x[t - 250:t], 0.01) for t in range(250, len(x))])
    s.expect_figures_reported({"the stressed 1-day 99% VaR": float(-np.quantile(st, 0.01)),
                               "the exceedances": float((x[250:] < -fc).sum()), "the turn's P&L": f["turn_pnl"],
                               "Windrush Water's days": f["wrw_days"], "the distance to a third": f["k_third_year"]})


@check("Hidden check", hidden=True, category="correctness", concept="risk.credit_exposure",
       feedback="A hidden replay of another history on another family in another base currency: your P&L differs from the "
       "reference. Nothing may assume rand, the turn's dates or that every holding is priced by the history.")
def other_replay(s):
    values = pd.Series({"BWS": 900_000.0, "ALD": 600_000.0, "SLH": 400_000.0, "GILT": 700_000.0})
    ccy = pd.Series({"BWS": "GBP", "ALD": "USD", "SLH": "EUR", "GILT": "GBP"})
    env = pd.read_parquet("bear_prices.parquet")
    got = s.call("replay", values, ccy, env, FX, "2024-02-01", "2025-06-30", "GBP")
    expect.close(float(got), ref_replay(values, ccy, env, "2024-02-01", "2025-06-30", "GBP"), rel=1e-9, what="a hidden replay")


@check("Nothing it is given changes", category="quality", concept="risk.currency_exposure",
       feedback="Pivot and compute on copies; values, currencies, the history and the rates must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("replay", VALUES.copy(), BOOK["currency"].copy(), pd.read_parquet("bear_prices.parquet"), FX.copy(),
                         "2023-11-08", "2026-02-10", "ZAR")
