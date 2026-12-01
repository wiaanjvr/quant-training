import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

KEYS = ["mean", "volatility", "skewness", "excess_kurtosis", "worst", "sd_to_robust"]
FUNDS = ["CPIT", "HAEF", "KGLD", "MWEF", "MWEI", "SGBE"]


def raw():
    return pd.read_csv("fund_prices.csv")


def reference_returns():
    """Built row by row from the long table, without pivot or pct_change."""
    by_fund = {}
    for row in raw().itertuples():
        by_fund.setdefault(row.fund_id, []).append((row.date, row.nav))
    out = {}
    for fund, rows in by_fund.items():
        rows.sort()
        out[fund] = pd.Series([b / a - 1 for (_, a), (_, b) in zip(rows, rows[1:])], index=[d for d, _ in rows[1:]])
    return pd.DataFrame(out)


def moments(x, periods):
    """Plain moment estimators written out, and a median absolute deviation by hand."""
    x = [float(v) for v in x]
    n = len(x)
    mean = sum(x) / n
    dev = [v - mean for v in x]
    m2, m3, m4 = (sum(d**k for d in dev) / n for k in (2, 3, 4))
    sd = math.sqrt(sum(d * d for d in dev) / (n - 1))
    srt = sorted(x)
    med = (srt[(n - 1) // 2] + srt[n // 2]) / 2
    ab = sorted(abs(v - med) for v in x)
    mad = (ab[(n - 1) // 2] + ab[n // 2]) / 2
    return {"mean": mean, "volatility": sd * math.sqrt(periods), "skewness": m3 / m2**1.5,
            "excess_kurtosis": m4 / m2**2 - 3, "worst": min(x), "sd_to_robust": sd / (1.4826 * mad)}


REF = reference_returns()


def profile(s, x, periods, what):
    got = s.call("risk_profile", x, periods)
    expect.true(isinstance(got, dict) and set(got) == set(KEYS), f"`{what}` should be a dict with the keys {KEYS}, but it is {short(got)}.")
    return got


@check("nav_returns: 782 dates by 6 funds, in date order, first date dropped", concept="fin.simple_return",
       feedback="Pivot the long table so that each fund is a column and each date a row, sort by date, and take each "
       "day's NAV over the day before's, minus 1. The first date has no previous NAV, so it has no return.")
def shape(s):
    got = s.call("nav_returns", raw())
    expect.true(isinstance(got, pd.DataFrame), f"`nav_returns(prices)` should be a DataFrame, but it is {short(got)}.")
    expect.equal(sorted(str(c) for c in got.columns), FUNDS, what="sorted(nav_returns(prices).columns)")
    expect.equal(got.shape, (782, 6), what="nav_returns(prices).shape")
    expect.equal([str(i)[:10] for i in got.index[[0, -1]]], ["2023-11-02", "2026-10-30"], what="first and last dates")
    for fund in FUNDS:
        expect.seq_close(list(got[fund].to_numpy()), list(REF[fund].to_numpy()), tol=1e-12, what=f"nav_returns(prices)['{fund}']")


@check("Returns are on NAV, for every fund", concept="fin.simple_return",
       feedback="Camille asked for NAV returns throughout. The investment trust's market price moves with its "
       "discount as well as with its assets, and open-ended funds have no market price at all.")
def on_nav(s):
    got = s.call("nav_returns", raw())
    expect.true(not got.isna().any().any(), "`nav_returns(prices)` contains NaN: open-ended funds have no market price, so the returns must come from `nav`.")
    expect.close(float(got["CPIT"].std()), float(REF["CPIT"].std()), kind="closed_form", what="nav_returns(prices)['CPIT'].std()")


@check("Volatility: the sample standard deviation times sqrt(252)", concept="prob.standard_deviation",
       feedback="Use the sample standard deviation (`ddof=1`; numpy's default is `ddof=0`) and annualise with the "
       "square root of the number of periods, not the number itself: variances add over independent periods, "
       "standard deviations do not.")
def volatility(s):
    for fund in ("MWEI", "SGBE"):
        got = profile(s, REF[fund], 252, f"risk_profile(returns['{fund}'], 252)")
        expect.close(got["volatility"], moments(REF[fund], 252)["volatility"], kind="closed_form",
                     what=f"risk_profile(returns['{fund}'], 252)['volatility']")
        expect.close(got["mean"], moments(REF[fund], 252)["mean"], kind="closed_form", what=f"risk_profile(returns['{fund}'], 252)['mean']")


@check("Skewness and excess kurtosis by the plain moment estimators", concept="prob.moments",
       feedback="With their defaults, `scipy.stats.skew` and `scipy.stats.kurtosis` average the cubed and fourth-power "
       "deviations over n and standardise by the moment variance; `kurtosis` already subtracts 3. pandas' `.skew()` "
       "and `.kurt()` apply small-sample corrections and give different numbers.")
def shape_moments(s):
    for fund in ("SGBE", "CPIT", "MWEI"):
        want = moments(REF[fund], 252)
        got = profile(s, REF[fund], 252, f"risk_profile(returns['{fund}'], 252)")
        for key in ("skewness", "excess_kurtosis"):
            expect.close(got[key], want[key], kind="closed_form", what=f"risk_profile(returns['{fund}'], 252)['{key}']")


@check("The worst day and the robust ratio", concept="ds.robust_summaries",
       feedback="The median absolute deviation is the median of the distances from the median. Times 1.4826 it "
       "estimates the standard deviation of a normal distribution, so the ratio is about 1 for normal data and "
       "larger when a few extreme days inflate the standard deviation.")
def robust(s):
    for fund in ("KGLD", "HAEF"):
        want = moments(REF[fund], 252)
        got = profile(s, REF[fund], 252, f"risk_profile(returns['{fund}'], 252)")
        expect.close(got["worst"], want["worst"], kind="closed_form", what=f"risk_profile(returns['{fund}'], 252)['worst']")
        expect.close(got["sd_to_robust"], want["sd_to_robust"], kind="closed_form", what=f"risk_profile(returns['{fund}'], 252)['sd_to_robust']")


@check("risk_table: one row per fund, the profile's columns in order, highest volatility first", concept="prob.moments",
       feedback="Index the table by fund, keep the six columns in the order of the brief, and sort by volatility "
       "with the most volatile fund first.")
def table(s):
    got = s.call("risk_table", REF, 252)
    expect.true(isinstance(got, pd.DataFrame), f"`risk_table(returns, 252)` should be a DataFrame, but it is {short(got)}.")
    expect.equal([str(c) for c in got.columns], KEYS, what="list(risk_table(returns, 252).columns)")
    want = sorted(FUNDS, key=lambda f: -moments(REF[f], 252)["volatility"])
    expect.equal([str(i) for i in got.index], want, what="list(risk_table(returns, 252).index)")
    for fund in FUNDS:
        expect.close(float(got.loc[fund, "excess_kurtosis"]), moments(REF[fund], 252)["excess_kurtosis"], kind="closed_form",
                     what=f"risk_table(returns, 252).loc['{fund}', 'excess_kurtosis']")


@check("A symmetric handful of returns", category="edge", concept="prob.moments",
       feedback="Five returns spaced evenly around 0 have no skew; their excess kurtosis is -1.3, thinner-tailed than a "
       "normal, and the robust ratio is close to 1. A plain list must work as well as a Series.")
def small(s):
    x = [-0.02, -0.01, 0.0, 0.01, 0.02]
    got = profile(s, x, 252, "risk_profile([-0.02, -0.01, 0.0, 0.01, 0.02], 252)")
    want = moments(x, 252)
    for key in KEYS:
        expect.close(got[key], want[key], tol=1e-12, rel=1e-9, what=f"risk_profile([-0.02, ..., 0.02], 252)['{key}']")


@check("Hidden check", hidden=True, category="edge", concept="prob.standard_deviation",
       feedback="A hidden case passes monthly returns for two other funds. The annualising factor is the square root of "
       "the number of periods a year you are given, not a fixed 252.")
def monthly(s):
    rng = np.random.default_rng(20261130)
    frame = pd.DataFrame({"AAA": rng.normal(0.006, 0.04, 60), "BBB": 0.007 - rng.exponential(0.03, 60) + 0.03})
    got = s.call("risk_table", frame, 12)
    for fund in ("AAA", "BBB"):
        for key in KEYS:
            expect.close(float(got.loc[fund, key]), moments(frame[fund], 12)[key], kind="closed_form", what=f"monthly {key}")
    expect.equal([str(i) for i in got.index], sorted(["AAA", "BBB"], key=lambda f: -frame[f].std()), what="order")


@check("Hidden check", hidden=True, category="quality", concept="fin.simple_return",
       feedback="The functions must leave the data they are given unchanged: work on a copy, or on new objects built "
       "from it, rather than adding columns or sorting in place.")
def no_mutation(s):
    s.expect_no_mutation("nav_returns", raw())
    s.expect_no_mutation("risk_table", REF.copy(), 252)
    s.expect_no_mutation("risk_profile", REF["MWEI"].copy(), 252)
