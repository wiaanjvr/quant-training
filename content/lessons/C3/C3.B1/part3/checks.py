import copy

import numpy as np
import pandas as pd

from qcheck import check, expect, short

# Research's figures for Wren, read from the FY2025 statements and the notes by hand.
REVENUE_0, NWC_0, TAX = 2678.08, 371.45 + 252.49 - 291.25, 103.54 / 383.51
GROWTH = np.array([0.07, 0.065, 0.06, 0.05, 0.04])
PRICE = 72.85
CLAIMS = 176.37 + 1988.81 - 923.57 + 186.40 + 48.20 - 212.00
SHARES = 80.9156 + 1.80 * (1 - 41.50 / PRICE) + 1.20 * (1 - 63.00 / PRICE)


def house_wacc():
    rf = (1 + 0.04054 / 2) ** 2 - 1
    re = rf + 0.97 * 0.05
    rd = (1 + (0.04054 + 0.0165) / 2) ** 2 - 1
    e, d = PRICE * 80.9156, 176.37 + 1988.81 + 186.40
    return (e * re + d * rd * (1 - TAX)) / (e + d)


WACC = house_wacc()
BASE = {"growth_shift": 0.0, "ebitda_margin": 0.228, "capex_pct": 0.055, "wacc": WACC, "terminal_growth": 0.03}
RANGES = {"growth_shift": (-0.03, 0.03), "ebitda_margin": (0.20, 0.25), "capex_pct": (0.045, 0.065),
          "wacc": (WACC - 0.01, WACC + 0.01), "terminal_growth": (0.02, 0.035)}
DRIVERS = ["growth_shift", "ebitda_margin", "capex_pct", "wacc", "terminal_growth"]


def value(shift, margin, capex, rate, perpetual):
    """Independent vectorised model: value per share for arrays of the five drivers."""
    shift, margin, capex, rate, perpetual = [np.asarray(x, float)[..., None] for x in np.broadcast_arrays(shift, margin, capex, rate, perpetual)]
    revenue = REVENUE_0 * np.cumprod(1 + GROWTH + shift, axis=-1)
    dep = 0.05 * revenue
    nwc = 0.124 * revenue
    opening = np.concatenate([np.full(nwc[..., :1].shape, NWC_0), nwc[..., :-1]], axis=-1)
    fcff = (revenue * margin - dep) * (1 - TAX) + dep - revenue * capex - (nwc - opening)
    t = np.arange(1, 6)
    disc = (1 + rate) ** -t
    tv = fcff[..., -1] * (1 + perpetual[..., 0]) / (rate[..., 0] - perpetual[..., 0])
    ev = (fcff * disc).sum(-1) + tv * disc[..., -1]
    return (ev - CLAIMS) / SHARES


def scalar(d):
    return float(value(*[d[k] for k in DRIVERS]))


def mc_truth(base_wacc):
    """Mean and standard deviation of the value under the committee's view, by Gauss quadrature."""
    x, w = np.polynomial.hermite_e.hermegauss(10)
    w = w / w.sum()
    u, wu = np.polynomial.legendre.leggauss(10)
    wu, u = wu / wu.sum(), (u + 1) / 2
    z1, z2, a, b, c = np.meshgrid(x, x, u, u, u, indexing="ij")
    weight = np.einsum("i,j,k,l,m->ijklm", w, w, wu, wu, wu)
    v = value(0.015 * z1, 0.228 + 0.012 * z2, 0.045 + 0.02 * a, base_wacc - 0.01 + 0.02 * b, 0.02 + 0.015 * c)
    mean = float((weight * v).sum())
    var = float((weight * (v - mean) ** 2).sum())
    return mean, var**0.5, float((weight * (v - mean) ** 4).sum()) / var**2


FIELDS = {"range_low": "number", "range_high": "number", "central": "number",
          "verdict": ("below the range", "within the range", "above the range"),
          "bear_value": "number", "bull_value": "number",
          "risk_1": tuple(DRIVERS), "risk_2": tuple(DRIVERS), "risk_3": tuple(DRIVERS),
          "comps_in_range": "bool", "memo": "text"}
BEAR = {**BASE, "growth_shift": -0.03, "ebitda_margin": 0.20, "capex_pct": 0.065, "wacc": WACC + 0.01, "terminal_growth": 0.02}
BULL = {**BASE, "growth_shift": 0.02, "ebitda_margin": 0.245, "wacc": WACC - 0.005, "terminal_growth": 0.035}
COMPS_PRICE = 47.87  # part 2's EV/EBITDA price from the peers, to the cent


def findings(s):
    return s.findings(FIELDS, min_words=40)


@check("Wren's tornado over the committee's ranges", concept="val.value_drivers",
       feedback="Each row values the model twice, one driver at each end of its range and the rest at `BASE`; the "
       "swing is the absolute difference; rows run from the largest swing to the smallest.")
def wren_tornado(s):
    table = s.call("tornado", s.fn("wren_value"), dict(BASE), dict(RANGES))
    expect.is_type(table, pd.DataFrame, what="tornado(wren_value, BASE, ranges)")
    expect.true(list(table.columns) == ["low_value", "high_value", "swing"],
                f"`tornado(...)` should have the columns low_value, high_value and swing, but it has {short(list(table.columns))}.")
    expected = sorted(DRIVERS, key=lambda d: -abs(scalar({**BASE, d: RANGES[d][1]}) - scalar({**BASE, d: RANGES[d][0]})))
    expect.equal([str(i) for i in table.index], expected, what="the order of the tornado's rows")
    for d in DRIVERS:
        expect.close(table.loc[d, "low_value"], scalar({**BASE, d: RANGES[d][0]}), rel=1e-6, what=f'tornado(...).loc["{d}", "low_value"]')
        expect.close(table.loc[d, "high_value"], scalar({**BASE, d: RANGES[d][1]}), rel=1e-6, what=f'tornado(...).loc["{d}", "high_value"]')


@check("simulate_values reproduces from a seed and draws only from rng", concept="se.reproducibility",
       feedback="Every draw comes from the `rng` argument, so that the memo's range comes back exactly from the seed.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="simulate_values"),
                "`simulate_values` draws from global random state instead of `rng`.")
    s.expect_reproducible("simulate_values", 500, base=dict(BASE))


@check("The simulated values centre where the committee's view says they should", category="numerical",
       concept="val.monte_carlo_valuation",
       feedback="Check each distribution's parameters against the specification: standard deviations, not variances, "
       "for the normals, and the WACC uniform within one point either side of `base[\"wacc\"]`.")
def simulated_mean(s):
    n = 40_000
    mean, sd, kurtosis = mc_truth(WACC)
    values = np.asarray(s.call("simulate_values", n, rng=np.random.default_rng(20261211), base=dict(BASE)), dtype=float)
    expect.true(values.shape == (n,), f"`simulate_values({n}, rng, BASE)` should give {n} values, but its shape is {values.shape}.")
    expect.estimate(values.mean(), mean, sd / np.sqrt(n), what=f"simulate_values({n}, rng, BASE).mean()")
    expect.estimate(values.std(), sd, sd / 2 * np.sqrt((kurtosis - 1) / n), what=f"simulate_values({n}, rng, BASE).std()")


@check("FINDINGS: the range, the centre and the verdict reproduce from your own simulation", concept="val.false_precision",
       feedback="Simulate 20,000 values with `np.random.default_rng(20261201)` and `BASE`; round the 10th percentile "
       "down and the 90th up to multiples of 5, the median to the nearest 5; then place the price of 72.85 against "
       "the rounded range.")
def range_reproduces(s):
    found = findings(s)
    values = np.asarray(s.call("simulate_values", 20_000, rng=np.random.default_rng(20261201), base=dict(BASE)), dtype=float)
    p10, p50, p90 = np.percentile(values, [10, 50, 90])
    expect.close(found["range_low"], float(np.floor(p10 / 5) * 5), tol=1e-9, what="FINDINGS['range_low']")
    expect.close(found["range_high"], float(np.ceil(p90 / 5) * 5), tol=1e-9, what="FINDINGS['range_high']")
    expect.close(found["central"], float(np.round(p50 / 5) * 5), tol=1e-9, what="FINDINGS['central']")
    low, high = found["range_low"], found["range_high"]
    expected = "below the range" if PRICE < low else "above the range" if PRICE > high else "within the range"
    expect.equal(found["verdict"], expected, what="FINDINGS['verdict']")


@check("FINDINGS: the range agrees with research's", category="numerical", concept="val.monte_carlo_valuation",
       feedback="Research's own simulation gives about 60 to 110, central 80. A range more than one step away means "
       "the model or the simulation differs from the specification, not that the seed was unlucky.")
def range_agrees(s):
    found = findings(s)
    for key, expected in [("range_low", 60.0), ("range_high", 110.0), ("central", 80.0)]:
        expect.true(abs(found[key] - expected) <= 5.0 + 1e-9, f"FINDINGS['{key}'] is {found[key]}; research's is {expected}.")


@check("FINDINGS: the bear and bull scenarios", concept="val.scenarios",
       feedback="Each scenario is `BASE` with only the drivers the committee named replaced, valued with `wren_value`. "
       "The WACC moves relative to the base case: one point above it for the bear case, half a point below for the bull.")
def scenarios(s):
    found = findings(s)
    expect.close(found["bear_value"], scalar(BEAR), rel=1e-6, what="FINDINGS['bear_value']")
    expect.close(found["bull_value"], scalar(BULL), rel=1e-6, what="FINDINGS['bull_value']")


@check("FINDINGS: the three risks and the cross-check", concept="val.relative_valuation",
       feedback="The risks are the first three rows of the tornado over the committee's ranges, in order. The "
       "cross-check asks whether the peers' EV/EBITDA price from part 2 (about USD 48) lies within your range.")
def risks(s):
    found = findings(s)
    expected = sorted(DRIVERS, key=lambda d: -abs(scalar({**BASE, d: RANGES[d][1]}) - scalar({**BASE, d: RANGES[d][0]})))[:3]
    expect.equal([found["risk_1"], found["risk_2"], found["risk_3"]], expected, what="FINDINGS['risk_1'], ['risk_2'], ['risk_3']")
    expect.equal(bool(found["comps_in_range"]), bool(found["range_low"] <= COMPS_PRICE <= found["range_high"]),
                 what="FINDINGS['comps_in_range']")


@check("Hidden check", hidden=True, category="numerical", concept="val.monte_carlo_valuation",
       feedback="A hidden case passes a base case with another WACC. The simulated WACC must be centred on "
       "`base[\"wacc\"]`, not on Wren's figure written into the function.")
def other_base(s):
    n = 40_000
    base = {**BASE, "wacc": 0.085}
    mean, sd, _ = mc_truth(0.085)
    values = np.asarray(s.call("simulate_values", n, rng=np.random.default_rng(20261212), base=base), dtype=float)
    expect.estimate(values.mean(), mean, sd / np.sqrt(n), what="the simulated mean")


@check("Hidden check", hidden=True, category="quality", concept="val.sensitivity_tables",
       feedback="A hidden case calls `tornado` with another model and base case. It must value whatever model it is "
       "given and leave `base` exactly as it found it.")
def other_tornado(s):
    def toy(d):
        return 4.0 * d["x"] - 2.0 * d["y"]
    table = s.call("tornado", toy, {"x": 1.0, "y": 1.0}, {"y": (0.0, 3.0), "x": (0.5, 1.0)})
    expect.equal([str(i) for i in table.index], ["y", "x"], what="the order of the rows")
    s.expect_no_mutation("tornado", toy, {"x": 1.0, "y": 1.0}, {"y": (0.0, 3.0), "x": (0.5, 1.0)})
