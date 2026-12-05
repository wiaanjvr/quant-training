import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

POS = pd.read_csv("beaumont_positions.csv")
PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
SPREADS = pd.read_csv("spreads.csv", parse_dates=["date"])
NAVS = pd.read_csv("fund_prices.csv", parse_dates=["date"]).rename(columns={"fund_id": "ticker", "nav": "close"})
MARKET = pd.concat([PRICES.merge(SPREADS, on=["date", "ticker"]), NAVS[["date", "ticker", "close"]]], ignore_index=True)
FIELDS = {"hhi_after": "number", "bmh_days_after": "number", "var_after": "number", "lvar_after": "number",
          "var_cut": "number", "lvar_cut": "number"}
KEYS = ("value", "hhi", "effective_number", "top_share", "days", "profile", "var", "lvar", "cost", "not_liquidatable")


def reference(positions, market, as_of, c):
    """Holding by holding from plain arrays; the exit variance by explicit double sums over pairs."""
    m = market[market["date"] <= pd.Timestamp(as_of)].sort_values("date")
    val, days, cost, rets = {}, {}, {}, {}
    for h, kind, q, last in zip(positions["holding"], positions["kind"], positions["quantity"], positions["last_value"]):
        if kind == "private":
            val[h] = float(last)
            continue
        rows = m[m["ticker"] == h]
        px = rows["close"].to_numpy(float)
        val[h] = q * px[-1]
        rets[h] = px[1:] / px[:-1] - 1
        if kind == "fund":
            days[h], cost[h] = 1, 0.0
            continue
        adv = rows["volume"].to_numpy(float)[-20:].mean()
        days[h] = math.ceil(q / (0.2 * adv))
        cost[h] = val[h] * (0.5 * rows["spread_bps"].to_numpy(float)[-20:].mean() / 1e4
                            + rets[h].std(ddof=1) * math.sqrt(q / (days[h] * adv)))
    total = sum(val.values())
    w = [v / total for v in val.values()]
    names = list(days)
    cov = {(a, b): np.cov(rets[a], rets[b], ddof=1)[0, 1] for a in names for b in names}
    one = sum(val[a] * val[b] * cov[(a, b)] for a in names for b in names)
    exit_var = 0.0
    for k in range(1, max(days.values()) + 1):
        x = {a: val[a] * max(0.0, (days[a] - k + 1) / days[a]) for a in names}
        exit_var += sum(x[a] * x[b] * cov[(a, b)] for a in names for b in names)
    z = stats.norm.ppf(c)
    return {"value": total, "hhi": sum(v * v for v in w), "effective_number": 1 / sum(v * v for v in w), "top_share": max(w),
            "days": days, "profile": {D: sum(val[a] * min(1.0, D / days[a]) for a in names) / total for D in (1, 5, 21, 63)},
            "var": z * math.sqrt(one), "lvar": z * math.sqrt(exit_var) + sum(cost.values()), "cost": sum(cost.values()),
            "not_liquidatable": total - sum(val[a] for a in names)}


def agrees(s, positions, market, as_of, c, label):
    got = s.call("liquidity_risk", positions, market, as_of, c)
    expect.true(isinstance(got, dict) and all(k in got for k in KEYS),
                f"`liquidity_risk({label})` should return a dict with the keys {', '.join(KEYS)}; it returned {short(got)}.")
    ref = reference(positions, market, as_of, c)
    for key in ("value", "hhi", "effective_number", "top_share", "var", "lvar", "cost", "not_liquidatable"):
        expect.close(float(got[key]), ref[key], rel=1e-8, tol=1e-6, what=f'liquidity_risk({label})["{key}"]')
    for h, d in ref["days"].items():
        expect.equal(int(got["days"][h]), d, what=f'liquidity_risk({label})["days"][{h!r}]')
    for h in set(positions["holding"]) - set(ref["days"]):
        expect.true(pd.isna(got["days"][h]), f'liquidity_risk({label})["days"][{h!r}] should be NaN: it cannot be sold.')
    profile = got["profile"]
    expect.true(isinstance(profile, pd.Series) and list(profile.index) == [1, 5, 21, 63],
                f'`liquidity_risk({label})["profile"]` should be a Series indexed [1, 5, 21, 63]; it is {short(profile)}.')
    for D, v in ref["profile"].items():
        expect.close(float(profile[D]), v, rel=1e-9, what=f'liquidity_risk({label})["profile"][{D}]')


def after_sale():
    last = MARKET[MARKET["date"] == "2026-10-30"].set_index("ticker")["close"]
    pos = POS.copy()
    pos["quantity"] = pos["quantity"].astype(float)
    pos.loc[pos["holding"] == "BMH", "quantity"] -= 2_000_000
    pos.loc[pos["holding"] == "MWEI", "quantity"] += 2_000_000 * last["BMH"] / last["MWEI"]
    return pos


@check("The Beaumonts before the sale", concept="risk.liquidity_horizon",
       feedback="Concentration on every holding at its value; days by C1.3's rule (ETFs 1, private NaN); the profile and the "
       "VaRs on the sellable holdings only, with the daily sample covariance of their returns; costs from the 20-day "
       "spread and the square-root impact of each day's slice.")
def family(s):
    agrees(s, POS, MARKET, "2026-10-30", 0.99, "beaumont, market, '2026-10-30', 0.99")


@check("An earlier date and another confidence", category="edge", concept="fin.liquidity",
       feedback="Only rows dated on or before as_of: the close that day, the 20 volumes and spreads to it, the returns up "
       "to it. The confidence sets z for both VaRs; the costs do not depend on it.")
def earlier(s):
    agrees(s, POS, MARKET, "2026-03-31", 0.95, "beaumont, market, '2026-03-31', 0.95")


@check("FINDINGS: the staged sale", concept="risk.single_stock",
       feedback="Sell 2,000,000 BMH at the close of 30 October 2026 and buy MWEI with the proceeds at its NAV, then run the "
       "same engine. The cuts are (before - after) / before for each VaR.")
def findings(s):
    found = s.findings(FIELDS)
    before = reference(POS, MARKET, "2026-10-30", 0.99)
    after = reference(after_sale(), MARKET, "2026-10-30", 0.99)
    expect.close(found["hhi_after"], after["hhi"], rel=1e-8, what='FINDINGS["hhi_after"]')
    expect.equal(int(found["bmh_days_after"]), after["days"]["BMH"], what='FINDINGS["bmh_days_after"]')
    expect.close(found["var_after"], after["var"], rel=1e-8, what='FINDINGS["var_after"]')
    expect.close(found["lvar_after"], after["lvar"], rel=1e-8, what='FINDINGS["lvar_after"]')
    expect.close(found["var_cut"], (before["var"] - after["var"]) / before["var"], rel=1e-7, what='FINDINGS["var_cut"]')
    expect.close(found["lvar_cut"], (before["lvar"] - after["lvar"]) / before["lvar"], rel=1e-7, what='FINDINGS["lvar_cut"]')


@check("The adviser's note", concept="risk.concentration",
       feedback="report.md needs Method, Results and Limitations (at least 15 words each); Results must state the "
       "liquidity-adjusted VaR before and after the sale, written from the computed values.")
def note(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=15)
    before = found["lvar_after"] / (1 - found["lvar_cut"])
    s.expect_figures_reported({"the liquidity-adjusted VaR after the sale": found["lvar_after"],
                               "the liquidity-adjusted VaR before it": before}, rel=1e-6)


@check("Nothing it is given changes", category="quality", concept="fin.trading_costs",
       feedback="Filter, pivot and compute on copies: the positions and the market table must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("liquidity_risk", POS.copy(), MARKET.copy(), "2026-10-30", 0.99)


@check("Hidden check", hidden=True, category="correctness", concept="risk.liquidity_horizon",
       feedback="A hidden book replayed in the middle of a market crisis that never happened, where volumes collapse and "
       "spreads widen: your figures differ from the reference. Every figure must come from the market table you are given "
       "and the rows up to as_of, never from the firm's own prices or a fixed set of tickers.")
def crisis(s):
    env = pd.read_parquet("liquidity_crisis_prices.parquet")
    env["date"] = pd.to_datetime(env["date"])
    pos = pd.DataFrame({"holding": ["BMH", "ARDM", "KSC", "Private Credit Fund"], "kind": ["share", "share", "share", "private"],
                        "currency": "USD", "quantity": [2_000_000, 40_000, 10_000, 0], "last_value": [np.nan, np.nan, np.nan, 5e6]})
    agrees(s, pos, env, "2025-01-29", 0.99, "a hidden book in a crisis")


@check("Hidden check", hidden=True, category="edge", concept="fin.illiquidity",
       feedback="A hidden family in another currency whose thinnest shares take weeks to sell, at another confidence: your "
       "figures differ from the reference. Nothing may assume dollars, a particular stake, or that every holding sells "
       "within a fixed number of days.")
def rand_family(s):
    h = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
    q = h[h["client_id"] == "C028"].groupby(["ticker", "currency"], as_index=False)["quantity"].sum()
    q = q[q["currency"] == "ZAR"]
    pos = pd.DataFrame({"holding": q["ticker"], "kind": "share", "currency": "ZAR", "quantity": q["quantity"],
                        "last_value": np.nan}).reset_index(drop=True)
    agrees(s, pos, MARKET, "2026-10-30", 0.95, "a hidden rand family")
