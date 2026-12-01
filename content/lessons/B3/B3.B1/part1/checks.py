import math

import numpy as np

from qcheck import check, expect, short

MODEL = {"w_equity": 0.6, "mu_e": 0.07, "sd_e": 0.17, "mu_b": 0.035, "sd_b": 0.06, "rho": 0.2, "df": None}
FAT = {**MODEL, "df": 5}


def exact_moments(m):
    """Mean and sd from the two-asset variance formula, written via the weights of the two independent shocks."""
    w = m["w_equity"]
    a = w * m["sd_e"] + (1 - w) * m["sd_b"] * m["rho"]          # loading on Z1
    b = (1 - w) * m["sd_b"] * math.sqrt(1 - m["rho"] ** 2)      # loading on Z2
    return w * m["mu_e"] + (1 - w) * m["mu_b"], math.sqrt(a * a + b * b), a, b


MEAN, SD, A, B = exact_moments(MODEL)
# Under the fat-tailed model, from 40,000,000 draws each (the author's reference): P(R <= mean - 3 sd), against 0.00135
# for normal shocks, and P(|R - mean| <= sd), against 0.6827.
T_TAIL, T_TAIL_SE = 0.005617225, 0.0000118
T_CENTRE, T_CENTRE_SE = 0.742575875, 0.0000691


def ref_paths(wealth, spending, years, inflation, returns):
    """Path by path and year by year, in plain Python."""
    paths, ok = [], []
    for row in np.asarray(returns, dtype=float):
        w, alive, path = float(wealth), True, [float(wealth)]
        for t in range(years):
            need = spending * (1 + inflation) ** t
            if not alive or w < need:
                alive, w = False, 0.0
            else:
                w = max((w - need) * (1 + row[t]), 0.0)
            path.append(w)
        paths.append(path)
        ok.append(alive)
    return np.array(paths), np.array(ok)


def draws(s, model, years, paths, seed, what):
    r = s.call("draw_returns", model, years, paths, rng=np.random.default_rng(seed))
    expect.true(isinstance(r, np.ndarray) and r.shape == (paths, years), f"`{what}` should be an array of shape ({paths}, {years}), but it is {short(r)}.")
    return r


def engine(s, args, what):
    got = s.call("simulate_paths", *args)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`{what}` should be a tuple (path, success), but it is {short(got)}.")
    path, ok = np.asarray(got[0], dtype=float), np.asarray(got[1])
    return path, ok


def faulty_end_of_year(wealth, spending, years, inflation, returns):
    """Withdraws after growth instead of before."""
    returns = np.asarray(returns, dtype=float)
    current, alive = np.full(returns.shape[0], float(wealth)), np.ones(returns.shape[0], dtype=bool)
    path = [current.copy()]
    for t in range(years):
        current = np.maximum(current * (1 + returns[:, t]), 0.0) - spending * (1 + inflation) ** t
        alive &= current >= 0
        current = np.where(alive, current, 0.0)
        path.append(current.copy())
    return np.column_stack(path), alive


def faulty_no_inflation(wealth, spending, years, inflation, returns):
    """Spends the same nominal amount every year."""
    returns = np.asarray(returns, dtype=float)
    current, alive = np.full(returns.shape[0], float(wealth)), np.ones(returns.shape[0], dtype=bool)
    path = [current.copy()]
    for t in range(years):
        current = current - spending
        alive &= current >= 0
        current = np.where(alive, current, 0.0)
        current = np.maximum(current * (1 + returns[:, t]), 0.0)
        path.append(current.copy())
    return np.column_stack(path), alive


def faulty_strict(wealth, spending, years, inflation, returns):
    """Counts a plan that is exactly used up as a failure: it needs wealth strictly above 0 after every withdrawal."""
    returns = np.asarray(returns, dtype=float)
    current, alive = np.full(returns.shape[0], float(wealth)), np.ones(returns.shape[0], dtype=bool)
    path = [current.copy()]
    for t in range(years):
        current = current - spending * (1 + inflation) ** t
        alive &= current > 0
        current = np.where(alive, current, 0.0)
        current = np.maximum(current * (1 + returns[:, t]), 0.0)
        path.append(current.copy())
    return np.column_stack(path), alive


@check("portfolio_moments: a mean of 0.056 and a standard deviation of 0.1094", concept="prob.sum_variance",
       feedback="The mean is the weighted mean. The variance of w R_E + (1 - w) R_B is w^2 sd_e^2 + (1 - w)^2 sd_b^2 + "
       "2 w (1 - w) rho sd_e sd_b: the correlation enters through the covariance term.")
def moments(s):
    got = s.call("portfolio_moments", MODEL)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`portfolio_moments(MODEL)` should be a tuple (mean, sd), but it is {short(got)}.")
    expect.close(got[0], MEAN, kind="closed_form", what="portfolio_moments(MODEL)[0]")
    expect.close(got[1], SD, kind="closed_form", what="portfolio_moments(MODEL)[1]")


@check("draw_returns: shape, reproducibility and no global randomness", concept="se.reproducibility",
       feedback="Return an array of shape (paths, years), drawn only from the `rng` you are given: `rng.standard_normal` "
       "or `rng.standard_t`, never `np.random.normal` or a `.rvs` without `random_state`.")
def shape(s):
    draws(s, MODEL, 30, 200, 20261202, "draw_returns(MODEL, 30, 200, rng)")
    expect.true(not s.uses_global_random(within="draw_returns"), "`draw_returns` draws from global random state instead of `rng`.")
    s.expect_reproducible("draw_returns", MODEL, 5, 50)


@check("Normal returns with the model's mean and standard deviation", category="numerical", concept="prob.common_distributions",
       feedback="400,000 simulated years should average 0.056 with a standard deviation of 0.1094. A standard deviation "
       "of 0.1048 means the bond shock ignores the correlation; other gaps usually mean a variance was used where a "
       "standard deviation belongs.")
def normal(s):
    r = draws(s, MODEL, 40, 10_000, 20261203, "draw_returns(MODEL, 40, 10_000, rng)").ravel()
    n = r.size
    expect.estimate(float(r.mean()), MEAN, SD / math.sqrt(n), what="draw_returns(MODEL, 40, 10_000, rng).mean()")
    expect.estimate(float(r.std(ddof=1)), SD, SD / math.sqrt(2 * (n - 1)), what="draw_returns(MODEL, 40, 10_000, rng).std(ddof=1)")


@check("Student t shocks: the same spread, more quiet years and more extreme ones", category="numerical", concept="prob.fat_tails",
       feedback="Scale each t draw by sqrt((df - 2) / df) so that it has variance 1: only the shape of a year's return then "
       "changes. About 74% of years should land within one standard deviation of the mean (68% for normal shocks), and "
       "about 0.56% three or more standard deviations below it (0.13% for normal shocks).")
def fat(s):
    r = draws(s, FAT, 40, 10_000, 20261204, "draw_returns(FAT, 40, 10_000, rng)").ravel()
    n = r.size
    # Shares are binomial, so their standard errors are exact whatever the tails; a sample standard deviation is not
    # checked here because with 5 degrees of freedom its own sampling error has a power-law tail.
    centre = float((np.abs(r - MEAN) <= SD).mean())
    expect.estimate(centre, T_CENTRE, math.sqrt(T_CENTRE * (1 - T_CENTRE) / n + T_CENTRE_SE**2), what="share of years within one sd of the mean")
    tail = float((r <= MEAN - 3 * SD).mean())
    expect.estimate(tail, T_TAIL, math.sqrt(T_TAIL * (1 - T_TAIL) / n + T_TAIL_SE**2), what="share of years at or below mean - 3 sd")


@check("simulate_paths follows the briefing, year by year", concept="prob.simulation",
       feedback="Each year: withdraw that year's spending, the first year's times (1 + inflation)^(t - 1), before the "
       "return; a path that cannot pay in full has failed and holds 0 from then on; the rest grows by (1 + return), "
       "never below 0. Column 0 holds the starting wealth.")
def mechanics(s):
    rng = np.random.default_rng(20261205)
    returns = rng.normal(0.04, 0.2, (40, 12))
    want_path, want_ok = ref_paths(500.0, 60.0, 12, 0.03, returns)
    path, ok = engine(s, (500.0, 60.0, 12, 0.03, returns), "simulate_paths(500.0, 60.0, 12, 0.03, returns)")
    expect.true(path.shape == (40, 13), f"`path` should have shape (40, 13), but it has shape {path.shape}.")
    expect.seq_close(list(path.ravel()), list(want_path.ravel()), tol=1e-7, what="simulate_paths(...)[0]")
    expect.equal([bool(v) for v in ok], [bool(v) for v in want_ok], what="simulate_paths(...)[1]")


@check("A constant return reproduces the hand calculation", category="edge", concept="fin.compounding",
       feedback="With the same return every year there is nothing random: each year's wealth is last year's, less that "
       "year's inflated spending, times (1 + r). Thirty years must match that arithmetic exactly.")
def constant(s):
    returns = np.full((3, 30), 0.031)
    path, ok = engine(s, (3_000_000.0, 100_000.0, 30, 0.025, returns), "simulate_paths at a constant 3.1%")
    w, want = 3_000_000.0, [3_000_000.0]
    for t in range(30):
        w = (w - 100_000.0 * 1.025**t) * 1.031
        want.append(w)
    expect.seq_close(list(path[0]), want, tol=1e-6, what="simulate_paths at a constant 3.1%, path 0")
    expect.true(bool(np.all(ok)), "At a constant 3.1% the money lasts 30 years.")


@check("Your tests pass on a correct simulate_paths", concept="se.unit_tests",
       feedback="Each test must assert something true of the briefing's rules. Work each case out by hand first, and "
       "compare floats with `np.isclose` or `np.allclose` rather than `==`.")
def tests_sound(s):
    expect.true(len(s.tests()) >= 3, f"Write at least three `test_` functions; I found {len(s.tests())}.")
    sound = {name for name, passed, _ in s.run_tests(replace={"simulate_paths": lambda *a, **k: tuple(ref_paths(*a, **k))}) if passed}
    expect.true(len(sound) >= 3, "At least three of your tests should pass against a correct `simulate_paths`. "
                "A test that fails on correct code is asserting something that is not true.")


@check("Your tests catch spending taken at the end of the year", concept="se.unit_tests",
       feedback="Include a case where the order matters: one year at a large return shows whether the spending was taken "
       "before or after growth.")
def tests_timing(s):
    s.expect_tests_catch("simulate_paths", faulty_end_of_year, "withdraws after growth instead of before")


@check("Hidden check", hidden=True, category="quality", concept="se.unit_tests",
       feedback="Two hidden faulty versions must be caught: one keeps spending at the first year's amount, and one counts a "
       "plan whose last withdrawal leaves exactly 0 as a failure. Include a case, at a zero or constant return, where the "
       "inflated spending of later years changes the answer, and one that uses the money up exactly (pick numbers that "
       "are exact in binary): every year's spending was paid in full, so it is a success.")
def tests_rules(s):
    s.expect_tests_catch("simulate_paths", faulty_no_inflation, "spends the same nominal amount every year")
    s.expect_tests_catch("simulate_paths", faulty_strict, "fails a plan that is exactly used up")


@check("Hidden check", hidden=True, category="edge", concept="prob.simulation",
       feedback="A hidden case includes a year below -100%, a path that is exactly used up, and other parameters. A "
       "return below -100% leaves 0, and spending paid in full leaving exactly 0 is still a success.")
def extremes(s):
    returns = np.array([[-1.4, 0.1, 0.1], [0.0, 0.0, 0.0], [0.5, -0.2, 0.3], [0.0, 0.0, 2.0]])
    want_path, want_ok = ref_paths(475.0, 100.0, 3, 0.5, returns)
    path, ok = engine(s, (475.0, 100.0, 3, 0.5, returns), "edge cases")
    expect.seq_close(list(path.ravel()), list(want_path.ravel()), tol=1e-9, what="edge cases")
    expect.equal([bool(v) for v in ok], [bool(v) for v in want_ok], what="edge cases, success")
