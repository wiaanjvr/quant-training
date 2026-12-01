import csv
import math

import numpy as np
from scipy.integrate import quad

from qcheck import check, expect


def read(name, x, y):
    with open(name, encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return [float(r[x]) for r in rows], [float(r[y]) for r in rows]


INC_T, INC = read("income_path.csv", "time_years", "income_gbp_per_year")
RATE_T, RATE = read("rate_path.csv", "time_years", "rate")


def line(t, xs, ys):
    """The straight-line path through (xs, ys) at time t, written out segment by segment."""
    for i in range(len(xs) - 1):
        if xs[i] <= t <= xs[i + 1]:
            return ys[i] + (ys[i + 1] - ys[i]) * (t - xs[i]) / (xs[i + 1] - xs[i])
    return ys[-1] if t > xs[-1] else ys[0]


def ref_accumulated(t, xs, ys):
    """Exact integral of the straight-line rate path: each piece is a trapezoid."""
    total = 0.0
    for i in range(len(xs) - 1):
        lo, hi = xs[i], min(xs[i + 1], t)
        if hi <= lo:
            break
        total += (hi - lo) * (line(lo, xs, ys) + line(hi, xs, ys)) / 2
    return total


def ref_df(t, xs, ys):
    return math.exp(-ref_accumulated(t, xs, ys))


def ref_pv(T, it, ic, rt, rr):
    points = sorted({k for k in it + rt if 0 < k < T})
    return quad(lambda t: line(t, it, ic) * ref_df(t, rt, rr), 0, T, points=points or None, limit=500, epsabs=1e-10, epsrel=1e-12)[0]


@check(
    "discount_factor: exp of minus the accumulated rate",
    concept="calc.integral",
    feedback="The discount factor at t is e to the minus the integral of the rate from 0 to t. Between the given "
    "points the rate is a straight line, so the integral up to t includes the partial piece from the last point "
    "before t to t itself.",
)
def discount(s):
    for t in (1.0, 2.5, 6.2, 10.0):
        expect.close(s.call("discount_factor", t, RATE_T, RATE), ref_df(t, RATE_T, RATE), kind="numerical",
                     what=f"discount_factor({t}, rate_times, rates)")


@check(
    "A discount factor starts at 1 and falls while rates are positive",
    category="edge",
    concept="calc.integral",
    feedback="Nothing has accumulated at time 0, so the discount factor there is exactly 1. With positive rates the "
    "accumulated rate only grows, so the discount factor only falls.",
)
def starts_at_one(s):
    expect.close(s.call("discount_factor", 0.0, RATE_T, RATE), 1.0, kind="closed_form", what="discount_factor(0.0, rate_times, rates)")
    values = [s.call("discount_factor", t, RATE_T, RATE) for t in (0.5, 1.0, 4.0, 9.5)]
    expect.true(all(a > b for a, b in zip(values, values[1:])), "`discount_factor` should fall as t grows while every rate is positive.")


@check(
    "average_rate: the accumulated rate per year",
    concept="calc.fundamental_theorem",
    feedback="The average rate from 0 to t is the accumulated rate divided by t. At t = 0 that is 0/0, and its limit "
    "is the rate in force at the start of the path.",
)
def average(s):
    for t in (1.0, 5.0, 10.0):
        expect.close(s.call("average_rate", t, RATE_T, RATE), ref_accumulated(t, RATE_T, RATE) / t, kind="numerical",
                     what=f"average_rate({t}, rate_times, rates)")
    expect.close(s.call("average_rate", 0.0, RATE_T, RATE), RATE[0], kind="closed_form", what="average_rate(0.0, rate_times, rates)")


@check(
    "The slope of minus the log discount factor is the rate in force",
    category="numerical",
    concept="calc.derivative",
    feedback="By the fundamental theorem, the derivative of the accumulated rate at t is the rate at t. A central "
    "difference of -ln(discount_factor) with h = 1e-6 should return the rate path's value there to about six "
    "digits; if it does not, the accumulation is not following the path.",
)
def slope(s):
    fn = s.fn("discount_factor")
    for t in (0.75, 4.0, 8.3):
        numeric = -(math.log(fn(t + 1e-6, RATE_T, RATE)) - math.log(fn(t - 1e-6, RATE_T, RATE))) / 2e-6
        expect.close(numeric, line(t, RATE_T, RATE), rel=1e-5, what=f"the slope of -ln(discount_factor) at t = {t}")


@check(
    "pv_income: ten years of the Sinclair income",
    concept="calc.numerical_integration",
    feedback="Integrate the income rate times the discount factor from 0 to the horizon. Both paths bend at their "
    "points, so a method that does not know where the bends are can lose accuracy there: give `quad` the points, "
    "or use enough slices that the error is below one part in a million.",
)
def ten_years(s):
    expect.close(s.call("pv_income", 10, INC_T, INC, RATE_T, RATE), ref_pv(10, INC_T, INC, RATE_T, RATE), kind="numerical",
                 what="pv_income(10, income_times, income, rate_times, rates)")


@check(
    "pv_income for a shorter horizon",
    concept="calc.integral",
    feedback="The horizon is the upper limit of the integral; nothing paid after it counts, and the discount factor "
    "is still built from time 0.",
)
def shorter(s):
    expect.close(s.call("pv_income", 2.5, INC_T, INC, RATE_T, RATE), ref_pv(2.5, INC_T, INC, RATE_T, RATE), kind="numerical",
                 what="pv_income(2.5, income_times, income, rate_times, rates)")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="calc.fundamental_theorem",
    feedback="A hidden case uses a constant income and a constant rate, where the present value has a closed form "
    "from the antiderivative, c(1 - e to the -rT) / r. Your numerical integral must agree with it to one part in "
    "a million.",
)
def constant(s):
    got = s.call("pv_income", 8.0, [0.0, 8.0], [90_000.0, 90_000.0], [0.0, 8.0], [0.045, 0.045])
    expect.close(got, 90_000 * -math.expm1(-0.045 * 8) / 0.045, kind="numerical", what="pv_income(...) with constant paths")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.integral",
    feedback="A hidden case discounts at a rate of zero, where every discount factor is 1 and the present value is "
    "just the integral of the income path. The average rate is then zero at every time, including the limit at 0.",
)
def zero_rates(s):
    got = s.call("pv_income", 10, INC_T, INC, [0.0, 10.0], [0.0, 0.0])
    expect.close(got, float(np.trapezoid(INC, INC_T)), kind="numerical", what="pv_income(...) with a zero rate path")
    expect.close(s.call("average_rate", 0.0, [0.0, 10.0], [0.0, 0.0]), 0.0, kind="closed_form", what="average_rate(0.0, ...) on a zero path")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.numerical_integration",
    feedback="A hidden case has a rate path with a sharp turn between given points and a horizon that falls between "
    "them. The accumulated rate must follow the straight lines exactly, partial pieces included, and the outer "
    "integral must stay accurate across the turn.",
)
def kinked(s):
    rt, rr = [0.0, 0.25, 0.5, 4.0], [0.02, 0.08, 0.03, 0.035]
    for t in (0.1, 0.4, 3.3):
        expect.close(s.call("discount_factor", t, rt, rr), ref_df(t, rt, rr), kind="numerical", what=f"discount_factor({t}, ...)")
    expect.close(s.call("pv_income", 3.3, INC_T, INC, rt, rr), ref_pv(3.3, INC_T, INC, rt, rr), kind="numerical", what="pv_income(3.3, ...)")
