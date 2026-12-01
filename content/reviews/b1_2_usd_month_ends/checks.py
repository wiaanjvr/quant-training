import numpy as np

from qcheck import CheckFailed, check, expect, short

RATES = np.array([
    [1.0, 1.095108, 1.240213, 0.061148],
    [1.0, 1.067273, 1.249201, 0.061119],
    [1.0, 1.054082, 1.213170, 0.058687],
])
BALANCES = np.array([
    [2_000_000.0, 500_000.0, 1_200_000.0, 0.0],
    [0.0, 0.0, 300_000.0, 40_000_000.0],
    [750_000.0, 2_250_000.0, 0.0, 5_000_000.0],
])


def expect_totals(actual, balances, rates, what):
    expected = np.array([[sum(balances[i, c] * rates[d, c] for c in range(balances.shape[1]))
                          for d in range(rates.shape[0])] for i in range(balances.shape[0])])
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should give a NumPy array, but it gave {short(actual)}.")
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}: families by dates.")
    for index in np.ndindex(expected.shape):
        expect.close(float(actual[index]), float(expected[index]), kind="money", what=f"{what}{list(index)}")


@check(
    "Three families at three month ends",
    concept="la.matrix_multiplication",
    feedback="Entry [i, d] is family i's balances dotted with date d's rates: a row of `balances` against a "
    "row of `rates`, which is a column of `rates.T`.",
)
def three_by_three(s):
    expect_totals(s.call("usd_totals", BALANCES, RATES), BALANCES, RATES, "usd_totals(balances, rates)")


@check(
    "Two families at three month ends: families by dates",
    concept="la.matmul_shapes",
    feedback="(families, currencies) times (currencies, dates) is (families, dates). With two families and "
    "three dates, a result the wrong way round has the wrong shape.",
)
def two_families(s):
    expect_totals(s.call("usd_totals", BALANCES[:2], RATES), BALANCES[:2], RATES, "usd_totals(balances[:2], rates)")


@check(
    "Four month ends: a product without the transpose would run and be wrong",
    category="edge",
    concept="la.matmul_shapes",
    feedback="With four dates and four currencies, `balances @ rates` runs, because the sizes happen to match, "
    "and converts at the wrong rates. Only `rates.T` puts the currencies where the product removes them.",
)
def square(s):
    rates = np.vstack([RATES, [1.0, 1.071, 1.229, 0.0571]])
    expect_totals(s.call("usd_totals", BALANCES, rates), BALANCES, rates, "usd_totals(balances, four_dates)")


@check(
    "Tables with different currencies are refused",
    category="edge",
    concept="la.matmul_shapes",
    feedback="Compare the number of currencies in the two tables and raise `ValueError` when they differ.",
)
def mismatch(s):
    expect.raises(ValueError, s.fn("usd_totals"), BALANCES[:, :3], RATES, what="usd_totals(three currencies, four currencies)")
