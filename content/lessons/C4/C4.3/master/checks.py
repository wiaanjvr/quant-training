import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

WEIGHTS = pd.read_csv("okafor_weights.csv").set_index("ticker")["weight"]
_px = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
_fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
_fx["USD"] = 1.0
_ccy = pd.read_csv("securities.csv").set_index("ticker")["currency"]
REGIMES = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
RETURNS = pd.DataFrame({t: _px[t] * _fx[_ccy[t]] for t in WEIGHTS.index}).pct_change().iloc[1:]
FIELDS = {"volatility": "number", "calm": "number", "stress": "number", "calm_correlation": "number",
          "stress_correlation": "number", "pair_p_value": "number", "pair_significant": "bool",
          "report": ("calm volatility", "last year's volatility", "three-year volatility with its calm-to-stress range")}


def stats_for(x, w):
    """Volatility from an explicitly centred matrix and the mean off-diagonal entry of np.corrcoef."""
    a = x.to_numpy(dtype=float)
    centred = a - a.mean(axis=0)
    cov = centred.T @ centred / (len(a) - 1) * 252
    v = w.reindex(x.columns).fillna(0.0).to_numpy()
    c = np.corrcoef(a, rowvar=False)
    off = c[~np.eye(len(c), dtype=bool)]
    return len(a), float(np.sqrt(v @ cov @ v)), float(off.mean())


def reference(returns, w, regimes):
    lab = {d: regimes[d] for d in regimes.index if d in returns.index}
    out = {}
    for label in sorted(set(lab.values())):
        days = [d for d in returns.index if lab.get(d) == label]
        out[label] = stats_for(returns.loc[days], w)
    out["all"] = stats_for(returns, w)
    return out


def table(s, returns, w, regimes, label):
    got = s.call("regime_risk", returns, w, regimes)
    expect.true(isinstance(got, pd.DataFrame) and {"days", "volatility", "average_correlation"} <= set(got.columns),
                f"`regime_risk({label})` should return a DataFrame with columns days, volatility and average_correlation, "
                f"but it returned {short(got)}.")
    return got


def agrees(got, ref, label):
    expect.true(list(got.index) == list(ref),
                f"`regime_risk({label})` should have the rows {list(ref)}, in that order; it has {list(got.index)}.")
    for row, (n, vol, corr) in ref.items():
        expect.equal(int(got.loc[row, "days"]), n, what=f"regime_risk({label}).loc['{row}', 'days']")
        expect.close(float(got.loc[row, "volatility"]), vol, rel=1e-9, what=f"regime_risk({label}).loc['{row}', 'volatility']")
        expect.close(float(got.loc[row, "average_correlation"]), corr, rel=1e-9, tol=1e-12,
                     what=f"regime_risk({label}).loc['{row}', 'average_correlation']")


def environment(name, tickers):
    p = pd.read_parquet(f"{name}_prices.parquet")
    p["date"] = pd.to_datetime(p["date"])
    closes = p[p["ticker"].isin(tickers)].pivot(index="date", columns="ticker", values="close")[tickers]
    m = pd.read_csv(f"{name}_market.csv", parse_dates=["date"]).set_index("date")["regime"]
    return closes.pct_change().iloc[1:], m


@check("The Okafor trust, regime by regime", concept="port.correlation_instability",
       feedback="For each label, take the returns dated in that regime; compute the portfolio's annualised volatility "
       "(sample covariance x 252, weights by name) and the mean of the off-diagonal correlations. Rows in alphabetical "
       "order, then 'all'.")
def okafor(s):
    agrees(table(s, RETURNS, WEIGHTS, REGIMES, "returns, weights, regimes"), reference(RETURNS, WEIGHTS, REGIMES),
           "returns, weights, regimes")


@check("FINDINGS for the trust", concept="port.correlation_instability",
       feedback="Stress is the bear and high-volatility days together, as one set. The pair test compares Fisher's z for "
       "ELB and FEL on calm and on stress days, two-sided, with standard error sqrt(1/(n1 - 3) + 1/(n2 - 3)).")
def findings(s):
    found = s.findings(FIELDS)
    lab = REGIMES.reindex(RETURNS.index)
    calm, stress = RETURNS[lab == "calm"], RETURNS[lab.isin(["bear", "high_volatility"])]
    n_all, v_all, _ = stats_for(RETURNS, WEIGHTS)
    _, v_calm, c_calm = stats_for(calm, WEIGHTS)
    _, v_stress, c_stress = stats_for(stress, WEIGHTS)
    for key, value in (("volatility", v_all), ("calm", v_calm), ("stress", v_stress),
                       ("calm_correlation", c_calm), ("stress_correlation", c_stress)):
        expect.close(found[key], value, rel=1e-8, what=f'FINDINGS["{key}"]')
    r1, r2 = np.corrcoef(calm["ELB"], calm["FEL"])[0, 1], np.corrcoef(stress["ELB"], stress["FEL"])[0, 1]
    z = (math.atanh(r2) - math.atanh(r1)) / math.sqrt(1 / (len(calm) - 3) + 1 / (len(stress) - 3))
    expect.close(found["pair_p_value"], 2 * stats.norm.sf(abs(z)), tol=1e-6, what='FINDINGS["pair_p_value"]')
    expect.true(found["pair_significant"] == (2 * stats.norm.sf(abs(z)) < 0.05), 'FINDINGS["pair_significant"]: is the p-value below 0.05?')


@check("The report the trustees see", concept="port.estimation_window",
       feedback="A single number from calm days, or from one recent year, hides the range the portfolio has actually "
       "shown. Which choice gives the trustees both the central estimate and that range?")
def report(s):
    found = s.findings(FIELDS)
    expect.true(found["report"] == "three-year volatility with its calm-to-stress range",
                'FINDINGS["report"]: which figure tells the trustees what the portfolio did in the periods that matter?')


@check("The trustees' risk note", concept="port.correlation_instability",
       feedback="Write report.md from your code, with sections headed Method, Results and Limitations, each a few "
       "sentences; state the three-year, calm and stress volatilities from the computed values (an f-string), so that "
       "the note and the analysis cannot disagree.")
def note(s):
    s.report(["Method", "Results", "Limitations"], min_words=15)
    lab = REGIMES.reindex(RETURNS.index)
    _, v_all, _ = stats_for(RETURNS, WEIGHTS)
    _, v_calm, _ = stats_for(RETURNS[lab == "calm"], WEIGHTS)
    _, v_stress, _ = stats_for(RETURNS[lab.isin(["bear", "high_volatility"])], WEIGHTS)
    s.expect_figures_reported({"the three-year volatility": v_all, "the calm volatility": v_calm,
                               "the stress volatility": v_stress})


@check("Three assets, two regimes, by hand", category="edge", concept="la.correlation_matrix",
       feedback="The 'all' row uses every date; each regime row uses only its dates. The average correlation is the mean "
       "over the ordered pairs off the diagonal, the same as the mean over the three distinct pairs.")
def small(s):
    rng = np.random.default_rng(20261227)
    dates = pd.bdate_range("2026-01-05", periods=40)
    r = pd.DataFrame(rng.normal(0, 0.01, (40, 3)) + rng.normal(0, 0.008, (40, 1)), index=dates, columns=["X", "Y", "Z"])
    lab = pd.Series(np.where(np.arange(40) % 3 == 0, "storm", "quiet"), index=dates)
    w = pd.Series({"Z": 0.2, "X": 0.5, "Y": 0.3})
    agrees(table(s, r, w, lab, "three_assets, weights, two_regimes"), reference(r, w, lab), "three_assets, weights, two_regimes")


@check("Nothing passed in is changed", category="quality", concept="port.portfolio_variance",
       feedback="Select and align into new objects; never write labels or columns into what you were given.")
def no_mutation(s):
    s.expect_no_mutation("regime_risk", RETURNS.iloc[:200].copy(), WEIGHTS.copy(), REGIMES.copy())


@check("Hidden check", hidden=True, category="correctness", concept="port.correlation_instability",
       feedback="A hidden portfolio is run on an alternative history of the market with a long bear phase. Your "
       "figures differ from the reference: check that each regime's days come from matching dates, not positions, and "
       "that volatility and correlation are computed on exactly those days.")
def bear_market(s):
    tickers = ["ALD", "BSA", "IRA", "KSC", "PNF", "THB", "ABE", "MMU"]
    r, m = environment("bear", tickers)
    w = pd.Series([0.20, 0.15, 0.10, 0.15, 0.10, 0.10, 0.10, 0.10], index=tickers)
    agrees(table(s, r, w, m.sample(frac=1.0, random_state=7), "hidden market"), reference(r, w, m), "hidden market")


@check("Hidden check", hidden=True, category="edge", concept="port.estimation_window",
       feedback="A hidden case passes returns for a single year and regime labels for a much longer period, unsorted. "
       "Only labels that occur on the return dates get a row, and every label must be matched by date.")
def window(s):
    r = RETURNS.loc["2026-01-01":"2026-10-30"]
    unsorted = REGIMES.iloc[::-1]
    agrees(table(s, r, WEIGHTS, unsorted, "hidden window"), reference(r, WEIGHTS, REGIMES), "hidden window")


@check("Hidden check", hidden=True, category="edge", concept="port.portfolio_variance",
       feedback="A hidden case gives weights for only some of the assets. Assets without a weight count as zero in the "
       "volatility, but the average correlation is still over every asset in the returns.")
def partial_weights(s):
    w = WEIGHTS.sort_values().iloc[-6:]
    agrees(table(s, RETURNS, w, REGIMES, "hidden weights"), reference(RETURNS, w, REGIMES), "hidden weights")
