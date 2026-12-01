import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

YEARS = {"3M": 0.25, "6M": 0.5, "1Y": 1.0, "2Y": 2.0, "5Y": 5.0, "10Y": 10.0, "30Y": 30.0}


def curve(currency, date="2026-10-30"):
    with open("yield_curves.csv", encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["date"] == date and row["currency"] == currency]
    rows.sort(key=lambda row: YEARS[row["tenor"]])
    return np.array([YEARS[row["tenor"]] for row in rows]), np.array([float(row["yield"]) for row in rows])


def fitted(s, T, y, what):
    result = s.call("fit_curve", T, y)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`{what}` should return a pair `(coefficients, residuals)`, but gave {short(result)}.")
    coefficients, residuals = (np.asarray(x, dtype=float) for x in result)
    if coefficients.shape != (3,) or residuals.shape != y.shape:
        raise CheckFailed(f"`{what}` should give 3 coefficients and {len(y)} residuals, not shapes {coefficients.shape} and {residuals.shape}.")
    return coefficients, residuals


@check(
    "The closest quadratic to the gilt curve, and to the dollar curve",
    concept="la.least_squares",
    feedback="Least squares chooses a, b and c to make the sum of squared misses as small as possible. With the "
    "matrix X of columns 1, T and T^2, factorise X = QR and solve R c = Q'y.",
)
def coefficients(s):
    for currency in ("GBP", "USD"):
        T, y = curve(currency)
        found, _ = fitted(s, T, y, f"fit_curve(years, yields) for {currency}")
        X = np.column_stack([np.ones(len(T)), T, T**2])
        expected = np.linalg.lstsq(X, y, rcond=None)[0]
        for k, name in enumerate("abc"):
            expect.close(float(found[k]), float(expected[k]), rel=1e-8, tol=1e-12, what=f"{name} for the {currency} curve")


@check(
    "The residuals are orthogonal to 1, T and T squared",
    concept="la.orthogonality",
    feedback="The residuals are the yields minus the fitted curve, in that order. At the least-squares fit they are "
    "orthogonal to every column of X: X' r = 0.",
)
def orthogonal(s):
    T, y = curve("GBP")
    found, residuals = fitted(s, T, y, "fit_curve(years, yields)")
    X = np.column_stack([np.ones(len(T)), T, T**2])
    expect.true(np.allclose(residuals, y - X @ found, rtol=0, atol=1e-15), "`residuals` should be the yields minus the fitted values.")
    expect.true(float(np.abs(X.T @ residuals).max()) < 1e-12, f"X' r should be zero; its largest entry is {np.abs(X.T @ residuals).max():.3g}.")


@check(
    "The fit goes through QR",
    category="quality",
    concept="la.least_squares",
    feedback="Use `np.linalg.qr` and a triangular solve, as the brief asks, rather than `lstsq` or the normal equations.",
)
def uses_qr(s):
    expect.true(s.uses_call("qr", within="fit_curve"), "`fit_curve` does not call `np.linalg.qr`.")
