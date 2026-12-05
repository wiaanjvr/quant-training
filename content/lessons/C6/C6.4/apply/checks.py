import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

RETURNS = pd.read_csv("kaltenbach_returns.csv", parse_dates=["date"]).set_index("date")
COV = RETURNS.cov()
VALUES = pd.read_csv("kaltenbach_positions.csv").set_index("ticker")["value_eur"].reindex(COV.index).fillna(0.0)
NOTE = {"underlying": "FNM", "notional": 2_000_000.0, "price": 1.035, "spot_ratio": 28.62 / 35.00, "coupon": 0.09,
        "barrier": 0.75}
H = 21
FIELDS = {"shares_var99": "number", "shares_parametric99": "number", "note_var95": "number", "note_var99": "number",
          "total_var95": "number", "total_var99": "number", "breach_probability": "number", "linear_var99": "number",
          "shortcut": ("understates", "overstates")}
REFERENCE_SCENARIOS = 20_000_000
# The total's true quantiles and densities, from 20 million scenarios (c6a/gen_c64.py, c64_truth.json)
TOTAL = {0.95: (1775282.1, 9.089556314175217e-08), 0.99: (2550238.5, 2.3526146417757125e-08)}

SD_SHARES = math.sqrt(VALUES @ COV @ VALUES) * math.sqrt(H)
SD_FNM = math.sqrt(COV.loc["FNM", "FNM"] * H)
THRESHOLD = NOTE["barrier"] / NOTE["spot_ratio"] - 1          # FNM's 21-day return at the barrier
BREACH = stats.norm.cdf(THRESHOLD / SD_FNM)


def note_var(c):
    """Exact: the note's quantile lies below the barrier (the breach probability exceeds 1 - c), where its P&L is
    linear in FNM's return."""
    r = stats.norm.ppf(1 - c) * SD_FNM
    return -NOTE["notional"] * (NOTE["coupon"] + NOTE["spot_ratio"] * (1 + r) - NOTE["price"])


def note_density(c):
    r = stats.norm.ppf(1 - c) * SD_FNM
    return stats.norm.pdf(r / SD_FNM) / SD_FNM / (NOTE["notional"] * NOTE["spot_ratio"])


def quantile_se(c, density, n, reference=None):
    a = 1 - c
    se = math.sqrt(a * (1 - a) / n) / density
    return se * math.sqrt(1 + n / reference) if reference else se


def simulate(s, values, cov, n, seed, label):
    got = s.call("simulate_pnl", values, cov, NOTE, H, n, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, tuple) and len(got) == 2,
                f"`simulate_pnl({label})` should return a tuple (shares_pnl, note_pnl); it returned {short(got)}.")
    shares, note = (np.asarray(x, dtype=float) for x in got)
    expect.true(shares.shape == (n,) and note.shape == (n,),
                f"`simulate_pnl({label})` should return two arrays of length {n}; their shapes are {shares.shape} and {note.shape}.")
    return shares, note


@check("The family's scenarios: shares, note and everything", concept="risk.monte_carlo_var",
       feedback="One set of correlated draws for every factor; the note valued at maturity from FNM's own column of those "
       "draws; VaR as minus the (1 - c) quantile of the P&L. Each figure is compared with the truth, allowing for "
       "simulation error.")
def family(s):
    n = 100_000
    shares, note = simulate(s, VALUES, COV, n, 20261219, "values, cov, note, 21, 100_000, rng")
    expect.estimate(-np.quantile(shares, 0.01), stats.norm.ppf(0.99) * SD_SHARES,
                    quantile_se(0.99, stats.norm.pdf(stats.norm.ppf(0.99)) / SD_SHARES, n), what="the shares' 99% VaR")
    expect.estimate(-np.quantile(note, 0.05), note_var(0.95), quantile_se(0.95, note_density(0.95), n),
                    what="the note's 95% VaR")
    value, density = TOTAL[0.99]
    expect.estimate(-np.quantile(shares + note, 0.01), value, quantile_se(0.99, density, n, REFERENCE_SCENARIOS),
                    what="the 99% VaR of everything")


@check("The barrier is breached as often as the model says", concept="risk.simulation_design",
       feedback="FNM's simulated 21-day return falls below the barrier's threshold with the normal probability "
       "Phi(threshold / (daily sd x sqrt(21))): about 17.4%. Check the horizon scaling and which column is FNM.")
def breaches(s):
    n = 100_000
    _, note = simulate(s, VALUES, COV, n, 20261220, "values, cov, note, 21, 100_000, rng")
    share = float(np.mean(note < NOTE["notional"] * (NOTE["coupon"] + 1.0 - NOTE["price"]) - 1e-6))
    expect.estimate(share, BREACH, math.sqrt(BREACH * (1 - BREACH) / n), what="the share of scenarios that breach the barrier")


@check("Values matched to the covariance by name", category="edge", concept="la.cholesky",
       feedback="The values arrive in a different order from the covariance's columns: line them up by name before "
       "multiplying, or every scenario's P&L belongs to a portfolio nobody owns.")
def by_name(s):
    n = 100_000
    shares, _ = simulate(s, VALUES.iloc[::-1], COV, n, 20261221, "values in another order, cov, note, 21, 100_000, rng")
    expect.estimate(float(shares.std(ddof=1)), SD_SHARES, SD_SHARES / math.sqrt(2 * n),
                    what="the standard deviation of the shares' simulated P&L")


@check("Reproducible, and drawn only from rng", category="quality", concept="ds.numpy_random",
       feedback="Every draw must come from the rng you are given, so that a seed reproduces the run exactly.")
def reproducible(s):
    s.expect_reproducible("simulate_pnl", VALUES, COV, NOTE, H, 2000)
    expect.true(not s.uses_global_random(), "Your code draws from numpy's global random state somewhere; draw from `rng`.")


@check("FINDINGS: the formulas", concept="risk.parametric_var",
       feedback="The shares' parametric 99% VaR is z x sqrt(v' Sigma v) x sqrt(21) with the daily sample covariance; the "
       "shortcut adds the note's value, notional x price, to FNM's entry before applying the same formula.")
def findings_formulas(s):
    found = s.findings(FIELDS)
    z = stats.norm.ppf(0.99)
    expect.close(found["shares_parametric99"], z * SD_SHARES, rel=1e-9, what='FINDINGS["shares_parametric99"]')
    linear = VALUES.copy()
    linear["FNM"] += NOTE["notional"] * NOTE["price"]
    expect.close(found["linear_var99"], z * math.sqrt(linear @ COV @ linear) * math.sqrt(H), rel=1e-9,
                 what='FINDINGS["linear_var99"]')


@check("FINDINGS: the simulated figures", concept="risk.monte_carlo_var",
       feedback="Each simulated figure must lie within simulation error of the truth for at least 200,000 scenarios of the "
       "brief's model: 21 days, zero mean, the sample covariance of the file, the note as specified.")
def findings_simulated(s):
    found = s.findings(FIELDS)
    n = 200_000
    expect.estimate(found["shares_var99"], stats.norm.ppf(0.99) * SD_SHARES,
                    quantile_se(0.99, stats.norm.pdf(stats.norm.ppf(0.99)) / SD_SHARES, n), what='FINDINGS["shares_var99"]')
    for c in (0.95, 0.99):
        key = f"note_var{round(c * 100)}"
        expect.estimate(found[key], note_var(c), quantile_se(c, note_density(c), n), what=f'FINDINGS["{key}"]')
        value, density = TOTAL[c]
        key = f"total_var{round(c * 100)}"
        expect.estimate(found[key], value, quantile_se(c, density, n, REFERENCE_SCENARIOS), what=f'FINDINGS["{key}"]')
    expect.estimate(found["breach_probability"], BREACH, math.sqrt(BREACH * (1 - BREACH) / n),
                    what='FINDINGS["breach_probability"]')


@check("What the shortcut does", concept="risk.simulation_design",
       feedback="Compare your linear_var99 with your total_var99. A note whose 99% outcomes lie beyond its cliff loses more than "
       "a share position of the same value over the same moves.")
def shortcut(s):
    found = s.findings(FIELDS)
    expect.true(found["shortcut"] == "understates", 'FINDINGS["shortcut"]: is the shortcut\'s 99% figure above or below the simulated one?')
