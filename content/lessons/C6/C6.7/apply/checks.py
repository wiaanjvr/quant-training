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
NAMES = tuple(POS["holding"])
FIELDS = {"value": "number", "hhi": "number", "effective_number": "number", "top_share": "number",
          "look_through_bmh": "number", "bmh_days": "number", "week_share": "number", "var": "number", "lvar": "number",
          "sale_cost": "number", "bmh_risk_share": "number", "crisis_bmh_days": "number"}
Z99 = stats.norm.ppf(0.99)


def ref_table(positions, market, as_of, participation=0.2):
    """Per holding, from plain lists of the rows dated on or before as_of."""
    m = market[market["date"] <= pd.Timestamp(as_of)].sort_values("date")
    out = {}
    for h, kind, q, last in zip(positions["holding"], positions["kind"], positions["quantity"], positions["last_value"]):
        if kind == "private":
            out[h] = (float(last), np.nan, np.nan, np.nan, 0.0)
            continue
        rows = m[m["ticker"] == h]
        closes = rows["close"].to_numpy(float)
        value = q * closes[-1]
        if kind == "fund":
            out[h] = (value, np.nan, np.nan, 1, 0.0)
            continue
        adv = float(np.mean(rows["volume"].to_numpy(float)[-20:]))
        spread = float(np.mean(rows["spread_bps"].to_numpy(float)[-20:]))
        r = closes[1:] / closes[:-1] - 1
        d = math.ceil(q / (participation * adv))
        out[h] = (value, adv, spread, d, value * (0.5 * spread / 1e4 + r.std(ddof=1) * math.sqrt(q / (d * adv))))
    return pd.DataFrame.from_dict(out, orient="index", columns=["value", "adv", "spread_bps", "days", "cost"])


TABLE = ref_table(POS, MARKET, "2026-10-30")


def compare(s, positions, market, as_of, label):
    got = s.call("holding_liquidity", positions, market, as_of)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(positions["holding"])
                and {"value", "adv", "spread_bps", "days", "cost"} <= set(got.columns),
                f"`holding_liquidity({label})` should be a DataFrame indexed by holding with columns value, adv, spread_bps, "
                f"days and cost; it is {short(got)}.")
    ref = ref_table(positions, market, as_of)
    for h in ref.index:
        for col in ("value", "adv", "spread_bps", "days", "cost"):
            e, a = ref.at[h, col], got.at[h, col]
            if isinstance(e, float) and math.isnan(e):
                expect.true(a is None or (isinstance(a, float) and math.isnan(a)) or pd.isna(a),
                            f"`holding_liquidity({label}).loc[{h!r}, {col!r}]` should be NaN; it is {short(a)}.")
            else:
                expect.close(float(a), float(e), rel=1e-9, tol=1e-9, what=f"holding_liquidity({label}).loc[{h!r}, {col!r}]")


@check("The family's holdings, one row each", concept="risk.liquidity_horizon",
       feedback="ADV and spread are means over the last 20 dates up to as_of; days are ceil(q / (0.2 ADV)) for shares, 1 for "
       "ETFs and ETCs, NaN for the private fund; the cost is V (half the spread + daily vol x sqrt(q / (d ADV))).")
def family(s):
    compare(s, POS, MARKET, "2026-10-30", "family, market, '2026-10-30'")


@check("Another date: only what was known then", category="edge", concept="fin.liquidity",
       feedback="Every figure dated as_of uses only rows dated on or before it: the 20 volumes and spreads up to that day, "
       "that day's close and the returns up to it. Later rows in `market` must change nothing.")
def other_date(s):
    compare(s, POS, MARKET, "2025-06-30", "family, market, '2025-06-30'")


@check("FINDINGS: concentration", concept="risk.concentration",
       feedback="Weights are each holding's value, the private fund's included, over the total. Look-through adds MWEI's "
       "weight times BMH's weight in the index on 30 October 2026 (FY2025 shares_m x close x usd_per_unit).")
def concentration(s):
    found = s.findings(FIELDS)
    w = TABLE["value"] / TABLE["value"].sum()
    expect.close(found["value"], float(TABLE["value"].sum()), kind="money", what='FINDINGS["value"]')
    expect.close(found["hhi"], float((w ** 2).sum()), rel=1e-9, what='FINDINGS["hhi"]')
    expect.close(found["effective_number"], float(1 / (w ** 2).sum()), rel=1e-9, what='FINDINGS["effective_number"]')
    expect.close(found["top_share"], float(w.max()), rel=1e-9, what='FINDINGS["top_share"]')
    f = pd.read_csv("fundamentals.csv")
    shares = f[f["fiscal_year"] == 2025].set_index("ticker")["shares_m"]
    cur = pd.read_csv("securities.csv").set_index("ticker")["currency"]
    fx = pd.read_csv("fx_rates.csv")
    rate = {c: u for c, u in fx[fx["date"] == "2026-10-30"][["currency", "usd_per_unit"]].itertuples(index=False)}
    last = PRICES[PRICES["date"] == "2026-10-30"].set_index("ticker")["close"]
    caps = {t: shares[t] * last[t] * rate.get(cur[t], 1.0) for t in shares.index}
    expect.close(found["look_through_bmh"], float(w["BMH"] + w["MWEI"] * caps["BMH"] / sum(caps.values())), rel=1e-7,
                 what='FINDINGS["look_through_bmh"]')


@check("FINDINGS: how long the way out is", concept="fin.etf_mechanics",
       feedback="BMH's days at 20% of its 20-day ADV; within 5 days each liquid holding has sold min(1, 5 / days) of "
       "itself, the private fund nothing; in the crisis, the same rule with the environment's 20 volumes to 2025-01-29.")
def exit_time(s):
    found = s.findings(FIELDS)
    expect.equal(int(found["bmh_days"]), int(TABLE.at["BMH", "days"]), what='FINDINGS["bmh_days"]')
    liquid = TABLE[TABLE["days"].notna()]
    week = float((liquid["value"] * np.minimum(1.0, 5 / liquid["days"].astype(float))).sum() / TABLE["value"].sum())
    expect.close(found["week_share"], week, rel=1e-9, what='FINDINGS["week_share"]')
    env = pd.read_parquet("liquidity_crisis_prices.parquet")
    v = env[(env["ticker"] == "BMH") & (env["date"] <= "2025-01-29")].sort_values("date")["volume"].to_numpy(float)
    expect.equal(int(found["crisis_bmh_days"]), math.ceil(6_500_000 / (0.2 * v[-20:].mean())), what='FINDINGS["crisis_bmh_days"]')


@check("FINDINGS: the risk of a slow exit", concept="risk.single_stock",
       feedback="Use the liquid holdings and the daily sample covariance of their returns. VaR = z sqrt(V' S V); the "
       "liquidity-adjusted VaR adds up x_k' S x_k over every day of the sale, z times its square root, plus every cost. "
       "BMH's share is V_BMH (S V)_BMH / V' S V.")
def risk(s):
    found = s.findings(FIELDS)
    liquid = TABLE[TABLE["days"].notna()]
    names = list(liquid.index)
    closes = MARKET.pivot(index="date", columns="ticker", values="close")[names]
    S = closes.pct_change().iloc[1:].cov().to_numpy()
    V, d = liquid["value"].to_numpy(float), liquid["days"].to_numpy(float)
    total = sum((V * np.clip((d - k + 1) / d, 0, None)) @ S @ (V * np.clip((d - k + 1) / d, 0, None)) for k in range(1, int(d.max()) + 1))
    expect.close(found["var"], Z99 * math.sqrt(V @ S @ V), rel=1e-8, what='FINDINGS["var"]')
    expect.close(found["sale_cost"], float(TABLE["cost"].sum()), rel=1e-8, what='FINDINGS["sale_cost"]')
    expect.close(found["lvar"], Z99 * math.sqrt(total) + float(TABLE["cost"].sum()), rel=1e-8, what='FINDINGS["lvar"]')
    i = names.index("BMH")
    expect.close(found["bmh_risk_share"], V[i] * (S @ V)[i] / (V @ S @ V), rel=1e-8, what='FINDINGS["bmh_risk_share"]')


@check("The note for Ingrid", concept="risk.liquidity_horizon",
       feedback="report.md needs Method, Results and Limitations (at least 15 words each); Results must state the 1-day "
       "and liquidity-adjusted VaRs, written from the computed values.")
def note(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=15)
    s.expect_figures_reported({"the 1-day VaR": found["var"], "the liquidity-adjusted VaR": found["lvar"]})


@check("Nothing it is given changes", category="quality", concept="fin.alternatives",
       feedback="Filter, pivot and compute on copies: the positions and the market table must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("holding_liquidity", POS.copy(), MARKET.copy(), "2026-10-30")
