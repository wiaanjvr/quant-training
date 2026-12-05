import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

LEVELS = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
RETURNS = LEVELS.pct_change().iloc[1:]
FIELDS = {"friday": "number", "storm": "number", "january": "number", "method": "text"}
PATHS = 30


def forecast(s, returns, label):
    got = s.call("vol_forecast", returns)
    expect.true(isinstance(got, pd.Series) and got.index.equals(returns.index),
                f"`vol_forecast({label})` should return a Series on the same dates as `returns`; it returned {short(got)}.")
    values = got.to_numpy(dtype=float)
    missing = np.flatnonzero(np.isnan(values))
    expect.true(len(missing) == 0 or missing.max() < 21,
                f"`vol_forecast({label})` is NaN on {len(missing)} dates, the last at position {int(missing.max()) if len(missing) else 0}; "
                "at most the first 21 forecasts may be missing.")
    return values


def market(rng, segments):
    """Normal daily returns, one block per (annual volatility, days)."""
    x = np.concatenate([rng.normal(0.0, vol / math.sqrt(252), days) for vol, days in segments])
    return pd.Series(x, index=pd.bdate_range("2012-01-02", periods=len(x)))


def median_days(s, segments, level, rising, seed, label):
    rng = np.random.default_rng(seed)
    days = []
    for _ in range(PATHS):
        values = forecast(s, market(rng, segments), label)[segments[0][1]:]
        hits = np.flatnonzero(values >= level if rising else values <= level)
        days.append(int(hits[0]) + 1 if len(hits) else 10_000)
    return float(np.median(days))


@check("FINDINGS carry your forecasts", concept="risk.ewma",
       feedback="FINDINGS must hold your own function's forecasts on 2025-10-10, 2025-10-24 and 2026-01-30, annualised.")
def findings(s):
    values = pd.Series(forecast(s, RETURNS, "index_returns"), index=RETURNS.index)
    found = s.findings(FIELDS)
    for key, day in (("friday", "2025-10-10"), ("storm", "2025-10-24"), ("january", "2026-01-30")):
        expect.close(found[key], float(values.loc[day]), rel=1e-9, what=f'FINDINGS["{key}"]')
    expect.true(0.07 <= found["friday"] <= 0.17,
                f'FINDINGS["friday"] is {found["friday"]:.4f}; every honest estimate put the index between about 10% and '
                "15% a year on 10 October 2025, the Friday before the spell. Far lower suggests the forecast is not "
                "annualised; far higher, that it already sees the spell's returns.")


@check("The risk pack's note", concept="risk.volatility_estimation",
       feedback="report.md needs sections headed Method, Results and Limitations (15 words or more each); Results must state "
       "the Friday and storm forecasts written from the computed values, as decimals or percentages.")
def report(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=15)
    s.expect_figures_reported({"the Friday forecast": found["friday"], "the storm forecast": found["storm"]})


@check("No forecast uses a later return; the input is unchanged", category="edge", concept="risk.volatility_estimation",
       feedback="A forecast dated t may use only returns up to and including t. A centred window, a statistic of the whole "
       "series or a backward fill gives the past information it did not have.")
def no_lookahead(s):
    s.expect_no_lookahead("vol_forecast", RETURNS)
    s.expect_no_mutation("vol_forecast", RETURNS.copy())


@check("It reacts to a jump in volatility", concept="risk.ewma",
       feedback="On simulated markets whose volatility jumps from 10% to 30% a year, the forecast took too long to pass 20%. "
       "It is leaning on too much of the calm past: shorten the window or lower the decay factor.")
def reacts(s):
    days = median_days(s, [(0.10, 500), (0.30, 120)], 0.20, True, 20270101, "a market whose volatility jumps")
    expect.true(days <= 15, f"On a typical simulated path the forecast took {days:.0f} trading days to pass 20% after "
                "volatility tripled to 30%; the requirement is 15.")


@check("It is honest in a calm market", category="numerical", concept="risk.volatility_clustering",
       feedback="On long simulated calm markets, the next day's squared return divided by the forecast's daily variance "
       "should average about 1. Far above 1: the forecast is too noisy (too few days) or too low; far below: too high, or "
       "not annualised as asked.")
def honest(s):
    rng = np.random.default_rng(20270102)
    ratios = []
    for _ in range(20):
        r = market(rng, [(0.15, 1500)])
        values = forecast(s, r, "a calm market")
        daily_variance = values[63:-1] ** 2 / 252
        ratios.append(r.to_numpy()[64:] ** 2 / daily_variance)
    mean = float(np.mean(np.concatenate(ratios)))
    expect.true(0.85 <= mean <= 1.25, f"Tomorrow's squared return over your forecast daily variance averaged {mean:.2f} on "
                "calm simulated markets; an honest forecast gives between 0.85 and 1.25.")


@check("Hidden check", hidden=True, concept="risk.ewma",
       feedback="On simulated markets whose volatility falls back from 30% to 10%, the forecast stayed high for too long: it "
       "remembers the storm long after it has passed. A forecast that is slow to rise is usually slow to fall too.")
def lets_go(s):
    days = median_days(s, [(0.30, 500), (0.10, 150)], 0.15, False, 20270103, "a market that calms down")
    expect.true(days <= 40, f"On a typical simulated path the forecast took {days:.0f} trading days to fall below 15% after "
                "volatility fell to 10%; the requirement is 40.")


@check("Hidden check", hidden=True, category="edge", concept="risk.volatility_clustering",
       feedback="On an alternative history of the index that the firm never lived through, a calm bull market turned into a "
       "long high-volatility spell, and three weeks later your forecast had barely moved. It is anchored to the distant "
       "past.")
def other_history(s):
    m = pd.read_csv("high_volatility_market.csv", parse_dates=["date"]).set_index("date")
    r = m["index"].pct_change().iloc[1:]
    values = pd.Series(forecast(s, r, "another_history"), index=r.index)
    before = float(values.loc["2025-06-10"])
    after = float(values.iloc[r.index.get_loc(pd.Timestamp("2025-06-11")) + 14])
    expect.true(after >= 1.8 * before, f"Fifteen days into the spell the forecast was {after / before:.2f} times its value "
                "on the last calm day; the market's volatility had more than doubled.")
