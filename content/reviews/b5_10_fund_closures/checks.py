import numpy as np
from scipy import stats

from qcheck import check, expect

YEARS = np.array([1.5, 2.0, 2.0, 3.5, 4.0, 4.5, 5.0, 6.0, 6.5, 7.0, 8.0, 8.5, 9.0, 10.0, 11.0, 12.0])
CLOSED = np.array([1, 0, 1, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 0, 1, 0])


def median(y, c):
    c = np.asarray(c).astype(bool)
    r = stats.ecdf(stats.CensoredData(uncensored=y[c], right=y[~c]))
    below = r.sf.probabilities <= 0.5
    return float(r.sf.quantiles[below][0]) if below.any() else float("inf")


@check("Dev's sixteen funds", concept="stat.censoring",
       feedback="Open funds stay in every risk set up to their age; the median is the first closure time at which the "
       "Kaplan-Meier survival is 0.5 or less.")
def funds(s):
    expect.close(s.call("median_survival", YEARS.tolist(), CLOSED.tolist()), median(YEARS, CLOSED), tol=1e-12, what="median_survival(years, closed)")


@check("A median that is never reached", category="edge", concept="stat.survival_function",
       feedback="If the survival never falls to 0.5, the median is not estimable from the data: return infinity.")
def never(s):
    y = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    c = np.array([1, 0, 0, 0, 0])
    expect.equal(s.call("median_survival", y, c), float("inf"), what="median_survival(one closure among five)")


@check("Ties and censoring at the same time", category="edge", concept="stat.censoring",
       feedback="A fund still open at a closure time is at risk at that time.")
def ties(s):
    y = np.array([2.0, 2.0, 2.0, 3.0, 4.0, 4.0])
    c = np.array([1, 1, 0, 1, 1, 0])
    expect.close(s.call("median_survival", y, c), median(y, c), tol=1e-12, what="median_survival(tied ages)")


@check("All funds still open", category="edge", concept="stat.censoring",
       feedback="With no closures there is no event time and survival never falls to one half; the median is infinite.")
def all_open(s):
    expect.true(np.isinf(s.call("median_survival", [2.0, 4.0, 7.0], [0, 0, 0])),
                "With no closures the Kaplan-Meier median should be infinite.")


@check("All funds have closed", concept="stat.censoring",
       feedback="Without censoring the Kaplan-Meier median is the first time at which no more than half remain open.")
def all_closed(s):
    y = np.array([1.0, 2.0, 3.0, 4.0])
    expect.close(s.call("median_survival", y, [1, 1, 1, 1]), 2.0, tol=0.0,
                 what="median_survival(four closures)")


@check("A list or array gives a float", category="quality", concept="stat.survival_function",
       feedback="Convert both inputs to new arrays and return the median event time as a float, or infinity.")
def types(s):
    got = s.call("median_survival", YEARS.tolist(), CLOSED.tolist())
    expect.true(isinstance(got, (float, np.floating)), f"median_survival should return a float, but it returned {got}.")


@check("Inputs are not changed", category="quality", concept="stat.censoring",
       feedback="Compute masks and a running survival into new arrays; do not sort or overwrite the caller's data.")
def no_mutation(s):
    s.expect_no_mutation("median_survival", YEARS.copy(), CLOSED.copy())
