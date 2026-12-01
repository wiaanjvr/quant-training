import csv
import math

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

_CACHE = {}


def raw():
    """The history as (dates, tickers, array with NaN), and each date's regime, read with csv only."""
    if "X" not in _CACHE:
        with open("sleeve_history.csv", encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader)
            rows = list(reader)
        _CACHE["dates"] = [row[0] for row in rows]
        _CACHE["tickers"] = header[1:]
        _CACHE["X"] = np.array([[float(v) if v else math.nan for v in row[1:]] for row in rows])
        with open("regimes.csv", encoding="utf-8", newline="") as handle:
            _CACHE["regime"] = {row["date"]: row["regime"] for row in csv.DictReader(handle)}
    return list(_CACHE["dates"]), list(_CACHE["tickers"]), _CACHE["X"].copy(), dict(_CACHE["regime"])


def pairwise(X):
    """Pairwise-complete correlations and each column's own sample volatility, by hand."""
    n = X.shape[1]
    C = np.eye(n)
    for i in range(n):
        for j in range(i + 1, n):
            both = ~np.isnan(X[:, i]) & ~np.isnan(X[:, j])
            a, b = X[both, i] - X[both, i].mean(), X[both, j] - X[both, j].mean()
            C[i, j] = C[j, i] = (a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum())
    vol = np.array([np.std(X[~np.isnan(X[:, i]), i], ddof=1) for i in range(n)])
    return C, vol


def reference(X, floor=1e-6):
    C, vol = pairwise(X)
    values, V = np.linalg.eigh(C)
    repaired = bool(values[0] < floor)
    if repaired:
        B = (V * np.maximum(values, floor)) @ V.T
        d = np.sqrt(np.diag(B))
        C = B / d[:, None] / d[None, :]
    return C * vol[:, None] * vol[None, :], repaired


def frames():
    dates, tickers, X, regime = raw()
    history = pd.DataFrame(X, index=pd.Index(dates, name="date"), columns=tickers)
    stress = np.array([regime[d] == "high_volatility" for d in dates])
    return history, X, stress


def estimate(s, history, what, **kwargs):
    result = s.call("covariance_estimate", history, **kwargs)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`{what}` should return a pair `(Sigma, repaired)`, but gave {short(result)}.")
    Sigma = np.asarray(result[0], dtype=float)
    n = history.shape[1]
    if Sigma.shape != (n, n):
        raise CheckFailed(f"The Sigma from `{what}` has shape {Sigma.shape}; it should be {(n, n)}.")
    return Sigma, result[1]


def expect_matrix(found, expected, what):
    bad = ~np.isclose(found, expected, rtol=1e-8, atol=1e-14)
    if bad.any():
        i, j = (int(k) for k in np.argwhere(bad)[0])
        expect.close(float(found[i, j]), float(expected[i, j]), rel=1e-8, what=f"{what}[{i}, {j}]")


@check(
    "The normal estimate: every day, pairwise, and no repair needed",
    concept="la.covariance_matrix",
    feedback="Measure each correlation over the days both names have a return, each volatility over the days its "
    "name has one, and build D C D. The full history's correlation matrix has no eigenvalue below the floor, so it "
    "is used exactly as estimated.",
)
def normal(s):
    history, X, stress = frames()
    Sigma, repaired = estimate(s, history, "covariance_estimate(history)")
    expected, _ = reference(X)
    expect.equal(bool(repaired), False, what="the repaired flag for the normal estimate")
    expect_matrix(Sigma, expected, "covariance_estimate(history)")


@check(
    "stress_history: the 57 high-volatility days, chosen by date",
    concept="la.covariance_matrix",
    feedback="Take the dates whose regime is `high_volatility` in regimes.csv and keep the rows of history with those "
    "dates, in date order, with every column.",
)
def stress_rows(s):
    history, X, stress = frames()
    found = s.call("stress_history", history, pd.read_csv("regimes.csv"))
    if not isinstance(found, pd.DataFrame):
        raise CheckFailed(f"`stress_history(history, regimes)` should give a DataFrame, but gave {short(found)}.")
    expect.equal(list(found.index), list(history.index[stress]), what="the dates in stress_history(history, regimes)")
    expect.equal(list(found.columns), list(history.columns), what="the columns of stress_history(history, regimes)")


@check(
    "The stress estimate: repaired, accepted by Cholesky, variances untouched",
    concept="la.nearest_psd",
    feedback="On the high-volatility days the pairwise correlation matrix has negative eigenvalues. Repair the "
    "correlation matrix (clip at the floor, rebuild, restore the unit diagonal), then scale by the volatilities. "
    "Repairing the covariance matrix instead would change the variances: the diagonal of D C D must be each "
    "name's own sample variance (ddof=1) over its available days, before and after the repair.",
)
def stressed(s):
    history, X, stress = frames()
    Sigma, repaired = estimate(s, history[stress], "covariance_estimate(the stress days)")
    expected, _ = reference(X[stress])
    expect.equal(bool(repaired), True, what="the repaired flag for the stress estimate")
    expect_matrix(Sigma, expected, "covariance_estimate(the stress days)")
    try:
        np.linalg.cholesky(Sigma)
    except np.linalg.LinAlgError:
        raise CheckFailed("`np.linalg.cholesky` refuses the stress estimate: it is not positive definite.")
    _, vol = pairwise(X[stress])
    expect.true(np.allclose(np.diag(Sigma), vol**2, rtol=1e-10, atol=0), "The diagonal of the stress estimate is not each name's own variance.")


@check(
    "history is not modified",
    category="quality",
    concept="la.covariance_matrix",
    feedback="Never fill, drop or overwrite values in the DataFrame you are given: the other estimates are computed "
    "from the same history.",
)
def untouched(s):
    history, X, stress = frames()
    s.expect_no_mutation("covariance_estimate", history)


def reference_frame(history, floor=1e-6):
    return reference(history.to_numpy(dtype=float), floor)


def never_repairs(history, floor=1e-6):
    C, vol = pairwise(history.to_numpy(dtype=float))
    return C * vol[:, None] * vol[None, :], False


def correlation_only(history, floor=1e-6):
    Sigma, repaired = reference(history.to_numpy(dtype=float), floor)
    d = np.sqrt(np.diag(Sigma))
    return Sigma / d[:, None] / d[None, :], repaired


@check(
    "Your tests pass on a correct estimate",
    category="quality",
    concept="se.unit_tests",
    feedback="Write at least two functions whose names start with `test_`, each calling `covariance_estimate` and "
    "asserting something every correct estimate must satisfy. A test that fails on a correct estimate asserts "
    "something untrue.",
)
def tests_sound(s):
    outcomes = s.run_tests(replace={"covariance_estimate": reference_frame})
    expect.true(len(outcomes) >= 2, f"Ingrid asked for at least two tests; I found {len(outcomes)}.")
    failed = [(name, message) for name, ok, message in outcomes if not ok]
    if failed:
        raise CheckFailed(f"`{failed[0][0]}` fails against a correct estimate ({failed[0][1]}).")


@check(
    "Your tests catch an estimate that never repairs",
    concept="se.unit_tests",
    feedback="An unrepaired stress estimate has a negative eigenvalue, so Cholesky refuses it and its flag says "
    "False. A test on the high-volatility days that asks for either catches it.",
)
def catches_no_repair(s):
    sound = {name for name, ok, _ in s.run_tests(replace={"covariance_estimate": reference_frame}) if ok}
    caught = [name for name, ok, _ in s.run_tests(replace={"covariance_estimate": never_repairs}) if name in sound and not ok]
    expect.true(bool(caught), "Your tests all pass against an estimate that never repairs.")


@check(
    "Your tests catch an estimate that returns correlations",
    concept="se.unit_tests",
    feedback="A correlation matrix has ones on its diagonal; a covariance matrix has each name's variance there. "
    "Assert the diagonal against `history.var()`.",
)
def catches_correlation(s):
    sound = {name for name, ok, _ in s.run_tests(replace={"covariance_estimate": reference_frame}) if ok}
    caught = [name for name, ok, _ in s.run_tests(replace={"covariance_estimate": correlation_only}) if name in sound and not ok]
    expect.true(bool(caught), "Your tests all pass against an estimate that returns the correlation matrix.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.covariance_matrix",
    feedback="A hidden case passes a history with no gaps at all. Pairwise and complete-case estimation then agree, "
    "so the estimate must be the ordinary sample covariance matrix, unrepaired.",
)
def complete(s):
    history, X, stress = frames()
    clean = history.iloc[400:700, :12].dropna()
    Sigma, repaired = estimate(s, clean, "covariance_estimate(...)")
    expect.equal(bool(repaired), False, what="the repaired flag")
    expect_matrix(Sigma, np.cov(clean.to_numpy(), rowvar=False), "covariance_estimate(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.nearest_psd",
    feedback="A hidden case passes another floor. Every eigenvalue below the floor you are given must be raised to "
    "it, not to a fixed number.",
)
def other_floor(s):
    history, X, stress = frames()
    Sigma, repaired = estimate(s, history[stress], "covariance_estimate(..., floor=0.05)", floor=0.05)
    expect_matrix(Sigma, reference(X[stress], 0.05)[0], "covariance_estimate(..., floor=0.05)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.covariance_matrix",
    feedback="A hidden case passes the regimes table in a different row order. Rows must be matched to regimes by "
    "date, never by position.",
)
def by_date(s):
    history, X, stress = frames()
    shuffled = pd.read_csv("regimes.csv").sample(frac=1.0, random_state=20261201).reset_index(drop=True)
    found = s.call("stress_history", history, shuffled)
    expect.equal(list(found.index), list(history.index[stress]), what="the dates chosen with a reordered regimes table")
