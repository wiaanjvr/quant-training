import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
HOLD = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
KEYS = ("value", "historical", "parametric", "historical_money", "parametric_money", "returns_used")
FIELDS = {"value": "number", "day99_historical": "number", "day99_parametric": "number", "month95_historical": "number",
          "month95_parametric": "number", "larger_at_99": ("historical", "parametric")}


def raw_positions(client):
    return HOLD[HOLD["client_id"] == client][["ticker", "quantity", "currency"]].reset_index(drop=True)


def reference(positions, prices, base, confidence, horizon):
    """Independent route: rates looked up per (date, currency), quantities added by a dict, portfolio from values."""
    rate = {(d, c): u for d, c, u in FX[["date", "currency", "usd_per_unit"]].itertuples(index=False)}
    qty, ccy = {}, {}
    for t, q, c in positions.itertuples(index=False):
        qty[t] = qty.get(t, 0) + q
        ccy[t] = c
    dates = sorted(prices["date"].unique())
    close = {(d, t): p for d, t, p in prices[["date", "ticker", "close"]].itertuples(index=False)}

    def usd(d, c):
        return 1.0 if c == "USD" else rate[(d, c)]

    tickers = sorted(qty)
    level = np.array([[close[(d, t)] * usd(d, ccy[t]) / usd(d, base) for t in tickers] for d in dates])
    values = level[-1] * np.array([qty[t] for t in tickers])
    total = values.sum()
    daily = (level[1:] / level[:-1] - 1) @ (values / total)
    growth = np.cumprod(np.r_[1.0, 1 + daily])
    window = growth[horizon:] / growth[:-horizon] - 1
    hist = -np.quantile(window, 1 - confidence)
    par = stats.norm.ppf(confidence) * daily.std(ddof=1) * math.sqrt(horizon)
    return {"value": total, "historical": hist, "parametric": par, "historical_money": hist * total,
            "parametric_money": par * total, "returns_used": len(daily)}


def agrees(s, positions, prices, base, confidence, horizon, label):
    got = s.call("var_report", positions, prices, FX, base, confidence, horizon)
    expect.true(isinstance(got, dict) and set(KEYS) <= set(got),
                f"`var_report({label})` should return a dict with the keys {', '.join(KEYS)}; it returned {short(got)}.")
    ref = reference(positions, prices, base, confidence, horizon)
    for key in KEYS:
        if key == "returns_used":
            expect.equal(int(got[key]), ref[key], what=f'var_report({label})["{key}"]')
        else:
            expect.close(float(got[key]), ref[key], rel=1e-9, what=f'var_report({label})["{key}"]')


def environment(name):
    p = pd.read_parquet(f"{name}_prices.parquet")
    p["date"] = pd.to_datetime(p["date"])
    return p


@check("The Chen-Whitfield Family from raw custodian rows", concept="risk.historical_var",
       feedback="Add up a ticker held in several accounts before valuing it; convert to the base currency with the same "
       "day's rates; weight by today's values; read the 21-day historical figure from overlapping compounded returns, "
       "with np.quantile's default linear interpolation (another quantile rule moves the figure slightly).")
def family(s):
    agrees(s, raw_positions("C022"), PRICES, "USD", 0.95, 21, "chen_whitfield_rows, prices, fx_rates, 'USD', 0.95, 21")


@check("One share, held in two accounts", category="edge", concept="risk.var_definition",
       feedback="A ticker on several rows is one holding: add the quantities. With a single holding the portfolio's VaR is "
       "that share's own, in the base currency.")
def one_share(s):
    rows = pd.DataFrame({"ticker": ["BWS", "BWS"], "quantity": [12_000, 8_000], "currency": ["GBP", "GBP"]})
    agrees(s, rows, PRICES, "EUR", 0.99, 5, "two rows of one sterling share, prices, fx_rates, 'EUR', 0.99, 5")


@check("FINDINGS for the Nkosi trust", concept="risk.parametric_var",
       feedback="The trust reports in rand: every holding converted with usd_per_unit of its currency over that of ZAR. "
       "FINDINGS must carry your own function's figures for 1-day 99% and 1-month (21-day) 95%.")
def nkosi(s):
    found = s.findings(FIELDS)
    day = reference(raw_positions("C023"), PRICES, "ZAR", 0.99, 1)
    month = reference(raw_positions("C023"), PRICES, "ZAR", 0.95, 21)
    expect.close(found["value"], day["value"], rel=1e-9, what='FINDINGS["value"]')
    expect.close(found["day99_historical"], day["historical"], rel=1e-9, what='FINDINGS["day99_historical"]')
    expect.close(found["day99_parametric"], day["parametric"], rel=1e-9, what='FINDINGS["day99_parametric"]')
    expect.close(found["month95_historical"], month["historical"], rel=1e-9, what='FINDINGS["month95_historical"]')
    expect.close(found["month95_parametric"], month["parametric"], rel=1e-9, what='FINDINGS["month95_parametric"]')
    expect.true(found["larger_at_99"] == "historical",
                'FINDINGS["larger_at_99"]: compare your two 1-day 99% figures. Which is larger, and why would fat tails make it so?')


@check("The trustees' note", concept="risk.var_definition",
       feedback="report.md needs Method, Results and Limitations (at least 15 words each); Results must state the 1-month 95% "
       "historical and parametric VaR as percentages, written from the computed values.")
def note(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=15)
    s.expect_figures_reported({"the 1-month 95% historical VaR": found["month95_historical"],
                               "the 1-month 95% parametric VaR": found["month95_parametric"]})


@check("Nothing it is given changes", category="quality", concept="risk.historical_var",
       feedback="Group, pivot and convert into new objects; the positions, prices and rates you were given must come back "
       "unchanged.")
def no_mutation(s):
    s.expect_no_mutation("var_report", raw_positions("C022"), PRICES.copy(), FX.copy(), "USD", 0.99, 1)


@check("Hidden check", hidden=True, concept="risk.var_scaling",
       feedback="A hidden client reporting in a currency other than the dollar, with holdings in three currencies, at another "
       "confidence and horizon: your figures differ from the reference. Check the conversion to a non-dollar base, and "
       "that the horizon is applied to the historical figure through overlapping compounded returns.")
def other_client(s):
    for confidence, horizon in ((0.99, 1), (0.99, 10)):
        agrees(s, raw_positions("C004"), PRICES, "GBP", confidence, horizon, "a hidden client")


@check("Hidden check", hidden=True, category="edge", concept="risk.historical_var",
       feedback="A hidden price history the firm never lived through (a long bear market), with extra columns in the price "
       "table: your figures differ from the reference. Nothing in the function may depend on the firm's own prices or on "
       "the price table having only date, ticker and close.")
def other_market(s):
    agrees(s, raw_positions("C014"), environment("bear"), "USD", 0.95, 21, "a hidden market")
