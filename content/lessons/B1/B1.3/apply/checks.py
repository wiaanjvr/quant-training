import csv

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

TARGET = np.array([0.60, 0.30, 0.10])


def sheets():
    with open("factsheets.csv", encoding="utf-8", newline="") as handle:
        return {row["fund_id"]: [float(row["equity"]), float(row["bonds"]), float(row["cash"])] for row in csv.DictReader(handle)}


def columns(*funds):
    table = sheets()
    return np.array([table[f] for f in funds]).transpose()


def expect_array(actual, expected, what, kind="numerical"):
    expected = np.asarray(expected, dtype=float)
    if actual is None:
        raise CheckFailed(f"`{what}` gave None. A function with no `return` statement returns None.")
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should give a NumPy array, but it gave {short(actual)} ({type(actual).__name__}).")
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    for index in np.ndindex(expected.shape):
        expect.close(float(actual[index]), float(expected[index]), kind=kind, what=f"{what}{list(index)}")


def correct_mix(A, target):
    return np.linalg.solve(np.asarray(A, dtype=float), np.asarray(target, dtype=float))


def wrong_system(A, target):
    return np.linalg.solve(np.asarray(A, dtype=float).transpose(), np.asarray(target, dtype=float))


@check(
    "composition_matrix: one column per fund",
    concept="la.linear_systems",
    feedback="In A w = b, row i of A is asset class i and column j is fund j: the weights scale the funds, so "
    "the funds must be the columns. Build the list of each fund's three shares, then transpose it.",
)
def orientation(s):
    found = s.call("composition_matrix", pd.read_csv("factsheets.csv"), ["KCF", "OBA", "FGE"])
    expect_array(found, columns("KCF", "OBA", "FGE"), "composition_matrix(factsheets, ['KCF', 'OBA', 'FGE'])", kind="closed_form")
    four = s.call("composition_matrix", pd.read_csv("factsheets.csv"), ["WSB", "FGE", "SMM", "TGF"])
    expect_array(four, columns("WSB", "FGE", "SMM", "TGF"), "composition_matrix(factsheets, four funds)", kind="closed_form")


@check(
    "The Kingsmere, Otterburn and Fallowfield mix reproduces 60/30/10",
    concept="la.linear_systems",
    feedback="Solve A w = b with the funds as columns of A. The weights should multiply back out to exactly the "
    "target, and add up to one.",
)
def good_mix(s):
    A = s.call("composition_matrix", pd.read_csv("factsheets.csv"), ["KCF", "OBA", "FGE"])
    w = s.call("fund_mix", A, TARGET.copy())
    expect_array(w, [22 / 57, 25 / 114, 45 / 114], "fund_mix(A, target) for KCF, OBA, FGE")
    expect_array(columns("KCF", "OBA", "FGE") @ w, TARGET, "the factsheets times your weights")


@check(
    "A fragile mix is still solved",
    concept="la.conditioning",
    feedback="Kingsmere, Otterburn and Rydal have a condition number of about 250: badly conditioned, but not "
    "singular, so `fund_mix` should return the weights (absurd as they are) and leave the judging to whoever "
    "reads the condition number. Only a condition number above 1e12 counts as singular.",
)
def fragile(s):
    w = s.call("fund_mix", columns("KCF", "OBA", "RBF"), TARGET.copy())
    expect_array(w, [1 / 3, -43 / 3, 15.0], "fund_mix(A, target) for KCF, OBA, RBF")


@check(
    "Identical share classes raise ValueError, in either order",
    category="edge",
    concept="la.inverse",
    feedback="Two identical columns make the matrix singular, but rounding leaves its computed determinant at "
    "something like 1e-19, so a test for `det == 0` never fires. Whether NumPy then raises or returns garbage "
    "depends on the order of the columns. Check `np.linalg.cond(A) > 1e12` and turn any "
    "`np.linalg.LinAlgError` into a `ValueError`.",
)
def identical(s):
    fn = s.fn("fund_mix")
    expect.raises(ValueError, fn, columns("KCF", "OBA", "OBI"), TARGET.copy(), what="fund_mix(KCF, OBA, OBI as columns, target)")
    expect.raises(ValueError, fn, columns("OBI", "OBA", "KCF"), TARGET.copy(), what="fund_mix(OBI, OBA, KCF as columns, target)")


@check(
    "A fund that is an exact blend of two others raises ValueError",
    category="edge",
    concept="la.conditioning",
    feedback="A third fund that is half one fund and half another adds nothing new: the columns are dependent "
    "and the matrix is singular even though no two columns are equal. The condition number sees this; a "
    "comparison of columns would not.",
)
def blended(s):
    A = columns("WSB", "FGE", "WSB")
    A[:, 2] = 0.5 * A[:, 0] + 0.5 * A[:, 1]
    expect.raises(ValueError, s.fn("fund_mix"), A, TARGET.copy(), what="fund_mix(a matrix whose third column is a blend of the first two, target)")


@check(
    "A matrix that is not square raises ValueError",
    category="edge",
    concept="la.linear_systems",
    feedback="Four funds and three asset classes give three equations in four unknowns: there is no unique "
    "answer, and `np.linalg.solve` refuses with a `LinAlgError`. The promise is a `ValueError`.",
)
def not_square(s):
    expect.raises(ValueError, s.fn("fund_mix"), columns("WSB", "FGE", "SMM", "TGF"), TARGET.copy(), what="fund_mix(four funds, target)")


@check(
    "fund_mix solves; it never inverts",
    category="quality",
    concept="la.inverse",
    feedback="The firm's rule: solve a system with `np.linalg.solve`. Inverting first does about three times "
    "the arithmetic and gives answers that fit the equations less well when the matrix is badly conditioned.",
)
def no_inverse(s):
    expect.true(not s.uses_call("inv", within="fund_mix"), "`fund_mix` still calls `np.linalg.inv`.")
    expect.true(s.uses_call("solve", within="fund_mix"), "`fund_mix` should solve with `np.linalg.solve`.")


@check(
    "test_known_mix passes on a correct fund_mix",
    concept="ds.testing_helpers",
    feedback="The expected weights are right, and a correct solver reproduces them to within about 1e-16, but "
    "not always to the last bit. Compare arrays of floats with `np.testing.assert_allclose`, never with `==`.",
)
def test_passes(s):
    s.fn("test_known_mix")
    results = {name: (ok, message) for name, ok, message in s.run_tests({"fund_mix": correct_mix})}
    ok, message = results.get("test_known_mix", (False, "not run"))
    expect.true(ok, f"`test_known_mix` fails on a correct `fund_mix`: {message[:300]}")


@check(
    "test_known_mix still catches a solver that solves the wrong system",
    concept="se.debugging",
    feedback="A test repaired by loosening it until it passes is no test at all. Keep the default tolerance of "
    "`assert_allclose`, or one close to it, so that weights from the transposed system still fail.",
)
def test_catches(s):
    s.fn("test_known_mix")
    sound = {name for name, ok, _ in s.run_tests({"fund_mix": correct_mix}) if ok}
    expect.true("test_known_mix" in sound, "`test_known_mix` must first pass on a correct `fund_mix`.")
    results = {name: ok for name, ok, _ in s.run_tests({"fund_mix": wrong_system})}
    expect.true(not results.get("test_known_mix", True), "`test_known_mix` passes on a `fund_mix` that solves the transposed system.")
