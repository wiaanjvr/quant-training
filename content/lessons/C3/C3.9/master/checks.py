import numpy as np
import pandas as pd

import juniper_model as jm
from qcheck import check, expect, short

COLUMNS = ["growth", "ebitda_margin", "capex_pct", "wacc", "terminal_growth", "value"]
N = 40_000


def moments(rho):
    """Mean, standard deviation and kurtosis of the value under Tobias's view with correlation rho, by Gauss
    quadrature (Hermite for the normals through a Cholesky factor, Legendre for the uniforms)."""
    x, w = np.polynomial.hermite_e.hermegauss(10)
    w = w / w.sum()
    u, wu = np.polynomial.legendre.leggauss(10)
    wu, u = wu / wu.sum(), (u + 1) / 2
    z1, z2, a, b, c = np.meshgrid(x, x, u, u, u, indexing="ij")
    weight = np.einsum("i,j,k,l,m->ijklm", w, w, wu, wu, wu)
    v = jm.value_per_share(0.07 + 0.02 * z1, 0.175 + 0.012 * (rho * z1 + np.sqrt(1 - rho**2) * z2),
                           0.035 + 0.015 * a, 0.06 + 0.02 * b, 0.02 + 0.015 * c)
    mean = float((weight * v).sum())
    var = float((weight * (v - mean) ** 2).sum())
    return mean, var**0.5, float((weight * (v - mean) ** 4).sum()) / var**2


def simulate(s, n, rho, seed):
    what = f"simulate_correlated({n}, rng, {rho})"
    frame = s.call("simulate_correlated", n, rng=np.random.default_rng(seed), rho=rho)
    expect.is_type(frame, pd.DataFrame, what=what)
    expect.true(list(frame.columns) == COLUMNS, f"`{what}` should have the columns {', '.join(COLUMNS)} in that order, "
                f"but it has {short(list(frame.columns))}.")
    expect.true(len(frame) == n, f"`{what}` should have {n} rows, but it has {len(frame)}.")
    return frame, what


def spread_check(s, rho, seed):
    mean, sd, kurtosis = moments(rho)
    frame, what = simulate(s, N, rho, seed)
    se = sd / 2 * np.sqrt((kurtosis - 1) / N)
    expect.estimate(frame["value"].std(), sd, se, what=f'{what}["value"].std()')
    expect.estimate(frame["value"].mean(), mean, sd / np.sqrt(N), what=f'{what}["value"].mean()')


def reference_statement(values, price, step):
    p10, p50, p90 = np.percentile(values, [10, 50, 90])
    low, high = np.floor(p10 / step) * step, np.ceil(p90 / step) * step
    verdict = "below the range" if price < low else "above the range" if price > high else "within the range"
    return {"low": low, "high": high, "central": np.round(p50 / step) * step,
            "prob_below_price": round(float(np.mean(values < price)), 2), "verdict": verdict}


def statement_matches(s, values, price, step, label):
    result = s.call("fair_value_statement", values, price, step)
    expect.is_type(result, dict, what=label)
    expect.true(sorted(result) == ["central", "high", "low", "prob_below_price", "verdict"],
                f"`{label}` should return a dict with the keys low, high, central, prob_below_price and verdict, but "
                f"its keys are {short(sorted(result))}.")
    ref = reference_statement(np.asarray(values, dtype=float), price, step)
    for key in ["low", "high", "central", "prob_below_price"]:
        expect.close(result[key], float(ref[key]), tol=1e-9, what=f'{label}["{key}"]')
    expect.equal(result["verdict"], ref["verdict"], what=f'{label}["verdict"]')


@check("simulate_correlated: six columns, reproducible, drawn only from rng", concept="se.reproducibility",
       feedback="Every draw comes from the `rng` argument; the same seed must give the same frame and another seed "
       "a different one. The sixth column is the model's value for each row.")
def reproducible(s):
    simulate(s, 500, 0.6, 1)
    expect.true(not s.uses_global_random(within="simulate_correlated"),
                "`simulate_correlated` draws from global random state instead of `rng`.")
    s.expect_reproducible("simulate_correlated", 500, rho=0.6)


@check("Growth and margin have correlation rho and keep their own distributions", category="numerical",
       concept="val.monte_carlo_valuation",
       feedback="Build the margin's standard normal as `rho * z_growth + sqrt(1 - rho**2) * z_other`. Using "
       "`1 - rho` instead of the square root changes the margin's standard deviation as well as the correlation.")
def correlation(s):
    frame, what = simulate(s, N, 0.6, 20261207)
    expect.estimate(frame["growth"].corr(frame["ebitda_margin"]), 0.6, (1 - 0.6**2) / np.sqrt(N),
                    what=f'{what}: correlation of growth and ebitda_margin')
    for column, mu, sigma in [("growth", 0.07, 0.02), ("ebitda_margin", 0.175, 0.012)]:
        expect.estimate(frame[column].mean(), mu, sigma / np.sqrt(N), what=f'{what}["{column}"].mean()')
        expect.estimate(frame[column].std(), sigma, sigma / np.sqrt(2 * N), what=f'{what}["{column}"].std()')


@check("The value column is the model's value for each row", concept="val.monte_carlo_valuation",
       feedback="Value each row with `value_per_share` from its own five inputs, after the correlation is applied.")
def value_column(s):
    frame, what = simulate(s, 3000, -0.4, 5)
    expected = jm.value_per_share(*[frame[c].to_numpy() for c in COLUMNS[:5]])
    expect.true(np.allclose(frame["value"].to_numpy(), expected, rtol=1e-12),
                f'`{what}["value"]` should be the model applied to the same row\'s five inputs.')


@check("A positive correlation widens the spread of values as theory says", category="numerical",
       concept="val.scenarios",
       feedback="With rho = 0.6 the standard deviation of value should be about 28.6, against 26.2 for independent "
       "inputs. If yours is close to 26.2, the correlation is not reaching the margin that the model values.")
def wider(s):
    spread_check(s, 0.6, 20261208)


@check("A rho outside -1 to 1 raises ValueError", category="edge", concept="ds.numpy_random",
       feedback="Check `rho` before drawing: `sqrt(1 - rho**2)` of a negative number is NaN in NumPy, which would "
       "quietly fill the margin with NaN.")
def bad_rho(s):
    expect.raises(ValueError, s.fn("simulate_correlated"), 100, np.random.default_rng(1), 1.2,
                  what="simulate_correlated(100, rng, 1.2)")


@check("fair_value_statement on Juniper's simulated values", concept="val.false_precision",
       feedback="Low is the 10th percentile rounded down to the step, high the 90th rounded up, central the median "
       "rounded to the nearest step; the share below the price is rounded to two places; the verdict compares the "
       "price with the rounded range.")
def juniper(s):
    rng = np.random.default_rng(20261209)
    n = 20_000
    values = jm.value_per_share(rng.normal(0.07, 0.02, n), rng.normal(0.175, 0.012, n), rng.uniform(0.035, 0.05, n),
                                rng.uniform(0.06, 0.08, n), rng.uniform(0.02, 0.035, n))
    statement_matches(s, values, jm.PRICE, 5, "fair_value_statement(values, PRICE, 5)")


@check("Hidden check", hidden=True, category="edge", concept="val.false_precision",
       feedback="A hidden case has percentiles that are already exact multiples of the step, another step size, and "
       "prices below, inside and above the range. Rounding outwards must leave an exact multiple where it is, and "
       "the verdict compares the price with the rounded bounds.")
def rounding(s):
    values = np.linspace(70.0, 170.0, 101)  # 10th, 50th and 90th percentiles 80, 120 and 160 exactly
    for price, step in [(60.0, 5), (121.3, 2.5), (163.0, 10), (160.0, 20)]:
        statement_matches(s, values, price, step, f"fair_value_statement(values, {price}, {step})")


@check("Hidden check", hidden=True, category="numerical", concept="val.scenarios",
       feedback="A hidden case uses a negative correlation, which should narrow the spread of values below the "
       "independent case. The construction must work for either sign of rho.")
def narrower(s):
    spread_check(s, -0.6, 20261210)
