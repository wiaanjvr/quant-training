import numpy as np

from qcheck import check, expect

MWEI = [58.5774, 58.7489, 58.5843, 58.4765, 58.7097, 58.816, 59.1474, 59.6677, 59.3915]
INDEX = [1123.8, 1127.07, 1124.06, 1122.09, 1126.54, 1128.65, 1135.13, 1145.13, 1139.57]
HAEF = [8.1051, 8.1608, 8.1208, 8.1245, 8.1490, 8.1899, 8.2344, 8.3099, 8.2576]


def reference_tracking(fund, index):
    f, i = np.asarray(fund), np.asarray(index)
    daily = np.diff(f) / f[:-1] - np.diff(i) / i[:-1]
    return f[-1] / f[0] - i[-1] / i[0], float(np.std(daily, ddof=1) * np.sqrt(252))


@check("NAV per unit takes off the liabilities", concept="fin.pooled_vehicles",
       feedback="What the unit holders own is the assets less what the fund owes, shared across the units.")
def nav(s):
    s.expect_call("nav_per_unit", 512.6, 1.8, 8.6, returns=(512.6 - 1.8) / 8.6, tol=1e-9)


@check("A discount is a negative premium", concept="fin.etf_mechanics",
       feedback="Premium is market price over NAV, minus one: CPIT at 1.2710 against a NAV of 1.3793 is about -0.0785.")
def discount(s):
    s.expect_call("premium", 1.2710, 1.3793, returns=1.2710 / 1.3793 - 1, tol=1e-12)
    s.expect_call("premium", 119.4138, 119.3135, returns=119.4138 / 119.3135 - 1, tol=1e-12)


@check("An open-ended fund has no premium", category="edge", concept="fin.pooled_vehicles",
       feedback="An open-ended fund deals at NAV and has no market price. Return None, not zero: a zero would claim the price equals the NAV.")
def open_ended(s):
    result = s.call("premium", None, 21.0826)
    expect.true(result is None, f"`premium(None, 21.0826)` should return None; it returned {result!r}.")


@check("Thirty years of a 0.10% and a 0.90% charge", concept="fin.fees",
       feedback="One growth factor per year, (1 + g) x (1 - c), raised to the number of years. Subtracting the charge from the return, (1 + g - c), is a different convention and gives a different answer.")
def thirty_years(s):
    s.expect_call("value_after_charges", 1_000_000, 0.06, 0.001, returns=1_000_000 * (1.06 * 0.999) ** 30, tol=0.005)
    s.expect_call("value_after_charges", 1_000_000, 0.06, 0.009, returns=1_000_000 * (1.06 * 0.991) ** 30, tol=0.005)


@check("Years is a default argument that can be changed", category="edge", concept="py.default_args")
def years(s):
    s.expect_call("value_after_charges", 250_000, 0.05, 0.0045, returns=250_000 * (1.05 * 0.9955) ** 10, tol=0.005, years=10)
    s.expect_call("value_after_charges", 250_000, 0.05, 0.0045, 0, returns=250_000.0, tol=0.005)


@check("No charge means the gross return compounds untouched", category="edge", concept="fin.compounding")
def no_charge(s):
    s.expect_call("value_after_charges", 100.0, 0.07, 0.0, 12, returns=100.0 * 1.07 ** 12, tol=1e-9)


@check("Tracking difference of MWEI over nine days", concept="fin.tracking_difference",
       feedback="Tracking difference is the fund's total return minus the index's over the same period: both from first level to last.")
def difference(s):
    result = s.call("tracking", list(MWEI), list(INDEX))
    expect.true(isinstance(result, tuple) and len(result) == 2, f"`tracking(...)` should return a tuple (difference, error); it returned {result!r}.")
    expect.close(result[0], reference_tracking(MWEI, INDEX)[0], kind="closed_form", what="the tracking difference")


@check("Tracking error uses the sample standard deviation, annualised", concept="fin.tracking_difference",
       feedback="Take the daily return differences, then statistics.stdev (n - 1, not pstdev) and multiply by the square root of 252. Differences of levels, rather than of returns, are not the same thing.")
def error(s):
    _, err = s.call("tracking", list(MWEI), list(INDEX))
    expect.close(err, reference_tracking(MWEI, INDEX)[1], kind="closed_form", what="the tracking error")


@check("An active fund strays far from its index", concept="fin.tracking_difference")
def active(s):
    diff, err = s.call("tracking", list(HAEF), list(INDEX))
    want_diff, want_err = reference_tracking(HAEF, INDEX)
    expect.close(diff, want_diff, kind="closed_form", what="HAEF's tracking difference")
    expect.close(err, want_err, kind="closed_form", what="HAEF's tracking error")


@check("A perfect tracker has zero difference and zero error", category="edge", concept="fin.tracking_difference")
def perfect(s):
    diff, err = s.call("tracking", [50.0, 51.0, 50.49, 52.5], [1000.0, 1020.0, 1009.8, 1050.0])
    expect.close(diff, 0.0, tol=1e-12, what="the tracking difference of a perfect tracker")
    expect.close(err, 0.0, tol=1e-12, what="the tracking error of a perfect tracker")
