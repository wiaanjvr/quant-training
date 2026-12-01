import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import juniper_model as jm
from qcheck import check, expect, short

COLUMNS = ["growth", "ebitda_margin", "capex_pct", "wacc", "terminal_growth"]
N = 40_000


def truth():
    """Mean and standard deviation of the value on Tobias's view, by Gauss quadrature: Hermite nodes for the
    two normals, Legendre nodes for the three uniforms (converged to 1e-12 at 10 nodes each)."""
    x, w = np.polynomial.hermite_e.hermegauss(10)
    w = w / w.sum()
    u, wu = np.polynomial.legendre.leggauss(10)
    wu, u = wu / wu.sum(), (u + 1) / 2
    z1, z2, a, b, c = np.meshgrid(x, x, u, u, u, indexing="ij")
    weight = np.einsum("i,j,k,l,m->ijklm", w, w, wu, wu, wu)
    v = jm.value_per_share(0.07 + 0.02 * z1, 0.175 + 0.012 * z2, 0.035 + 0.015 * a, 0.06 + 0.02 * b, 0.02 + 0.015 * c)
    mean = float((weight * v).sum())
    return mean, float(np.sqrt((weight * (v - mean) ** 2).sum()))


MEAN, SD = truth()
P_BELOW = 0.826598  # share of values below 132.57, from 40 million draws (standard error 0.00006)


def inputs_of(s, n, seed=20261203):
    what = f"draw_inputs({n}, rng)"
    frame = s.call("draw_inputs", n, rng=np.random.default_rng(seed))
    expect.is_type(frame, pd.DataFrame, what=what)
    expect.true(list(frame.columns) == COLUMNS,
                f"`{what}` should have the columns {', '.join(COLUMNS)} in that order, but it has {short(list(frame.columns))}.")
    expect.true(len(frame) == n, f"`{what}` should have {n} rows, but it has {len(frame)}.")
    return frame


@check("draw_inputs: n rows and the five named columns", concept="val.monte_carlo_valuation",
       feedback="One row per joint draw and one column per input, named exactly as the model's arguments.")
def shape(s):
    inputs_of(s, 1000)


@check("The same seed reproduces the draws, and nothing comes from global random state", concept="se.reproducibility",
       feedback="Draw every number from the `rng` you are given (`rng.normal`, `rng.uniform`). `np.random.normal` "
       "and `random.random` use hidden global state, so a seed passed in would not reproduce the result.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="draw_inputs") and not s.uses_global_random(within="simulate_values"),
                "Your functions draw from global random state (`np.random....` or `random....`) instead of `rng`.")
    s.expect_reproducible("draw_inputs", 500)
    s.expect_reproducible("simulate_values", 500)


@check("The two normal inputs have the right means and standard deviations", category="numerical",
       concept="val.monte_carlo_valuation",
       feedback="`rng.normal(loc, scale, size)` takes the standard deviation as `scale`, not the variance. A growth "
       "standard deviation of 0.02 means most draws fall between 3% and 11%.")
def normals(s):
    frame = inputs_of(s, N)
    for column, mu, sigma in [("growth", 0.07, 0.02), ("ebitda_margin", 0.175, 0.012)]:
        expect.estimate(frame[column].mean(), mu, sigma / np.sqrt(N), what=f'draw_inputs({N}, rng)["{column}"].mean()')
        expect.estimate(frame[column].std(), sigma, sigma / np.sqrt(2 * N), what=f'draw_inputs({N}, rng)["{column}"].std()')


@check("The three uniform inputs stay within their bounds", category="numerical", concept="val.monte_carlo_valuation",
       feedback="`rng.uniform(low, high, size)` draws between `low` and `high`. The bounds matter here: they keep "
       "the WACC above terminal growth in every draw, so the terminal value always exists.")
def uniforms(s):
    frame = inputs_of(s, N)
    for column, low, high in [("capex_pct", 0.035, 0.05), ("wacc", 0.06, 0.08), ("terminal_growth", 0.02, 0.035)]:
        expect.true(frame[column].min() >= low and frame[column].max() <= high,
                    f'`draw_inputs({N}, rng)["{column}"]` should lie between {low} and {high}, but it runs from '
                    f"{frame[column].min():.5f} to {frame[column].max():.5f}.")
        expect.estimate(frame[column].mean(), (low + high) / 2, (high - low) / np.sqrt(12 * N),
                        what=f'draw_inputs({N}, rng)["{column}"].mean()')


@check("simulate_values is the model applied to draw_inputs", concept="val.monte_carlo_valuation",
       feedback="Call `draw_inputs(n, rng)` inside `simulate_values` and value its rows with `value_per_share`, so "
       "that the same generator state gives the same inputs in both.")
def consistent(s):
    values = np.asarray(s.call("simulate_values", 2000, rng=np.random.default_rng(11)), dtype=float)
    frame = s.call("draw_inputs", 2000, rng=np.random.default_rng(11))
    expected = jm.value_per_share(*[frame[c].to_numpy() for c in COLUMNS])
    expect.true(values.shape == (2000,), f"`simulate_values(2000, rng)` should be an array of 2000 values, but it has shape {values.shape}.")
    expect.true(np.allclose(values, expected, rtol=1e-12),
                "`simulate_values(2000, rng)` should equal the model applied to `draw_inputs(2000, rng)` made from the same seed.")


@check("The mean simulated value agrees with the exact mean of Tobias's view", category="numerical",
       concept="val.monte_carlo_valuation",
       feedback="The average of many simulated values must converge on the mean of the distribution the inputs "
       "describe. If every input check passes and this one fails, the inputs reach the model in the wrong places.")
def mean_value(s):
    values = np.asarray(s.call("simulate_values", N, rng=np.random.default_rng(20261204)), dtype=float)
    expect.estimate(values.mean(), MEAN, SD / np.sqrt(N), what=f"simulate_values({N}, rng).mean()")


@check("About 83% of simulated values lie below the price", category="numerical", concept="val.false_precision",
       feedback="The share of draws whose value is below 132.57 estimates the probability under Tobias's view. A "
       "share far from 0.83 means the distribution's width or position is wrong.")
def below_price(s):
    values = np.asarray(s.call("simulate_values", N, rng=np.random.default_rng(20261205)), dtype=float)
    expect.estimate((values < jm.PRICE).mean(), P_BELOW, np.sqrt(P_BELOW * (1 - P_BELOW) / N),
                    what=f"(simulate_values({N}, rng) < PRICE).mean()")


@check("The distribution is drawn", category="quality", concept="ds.seaborn_distributions",
       feedback="Draw the simulated values with `sns.histplot` (or `sns.kdeplot`) at the top level of your file, "
       "and mark the price on it.")
def histogram(s):
    drawn = any(ax.patches or ax.lines for n in plt.get_fignums() for ax in plt.figure(n).axes)
    expect.true(drawn, "No chart of the simulated values was drawn.")
