from decimal import Decimal, getcontext

import numpy as np

from qcheck import CheckFailed, chart_title, check, expect, short

getcontext().prec = 60
SECOND = 31_536_000
DEPOSIT = (1_000_000, 0.04, 10)


def exact_value(principal, rate, years, m):
    """V0 (1 + r/m)^(mT) to 60 significant digits from the exact binary values of the inputs: an
    independent reference that no float formula can reproduce by accident."""
    x = Decimal(float(rate)) / Decimal(int(m))
    return float(Decimal(principal) * ((1 + x).ln() * Decimal(int(m)) * Decimal(years)).exp())


def exact_continuous_rate(rate, m):
    return float(Decimal(int(m)) * (1 + Decimal(float(rate)) / Decimal(int(m))).ln())


def exact_periodic_rate(continuous, m):
    return float(Decimal(int(m)) * ((Decimal(float(continuous)) / Decimal(int(m))).exp() - 1))


def value(s, m, principal=1_000_000, rate=0.04, years=10):
    label = m if not isinstance(m, int) or m < 10**6 else f"{m:_}"
    return s.call("compound_value", principal, rate, years, m), f"compound_value({principal:_}, {rate}, {years}, {label})"


@check(
    "Yearly and monthly compounding on the Ashworths' deposit",
    concept="fin.compounding",
    feedback="Each of the m periods a year adds rate / m of the balance, and there are m times years periods: "
    "the value is the principal times (1 + rate / m) to the power m times years.",
)
def ordinary(s):
    for m in (1, 12):
        got, what = value(s, m)
        expect.close(got, exact_value(*DEPOSIT, m), kind="closed_form", what=what)


@check(
    "Every second, to one part in a billion",
    concept="calc.exp_log",
    feedback="At 31,536,000 periods a year, 0.04 / m is about 1.3e-9, and storing 1 + 0.04 / m as a float rounds "
    "away part of it; the exponent then multiplies that rounding thirty million times. Rewrite the power as "
    "exp(m * years * ln(1 + r / m)) and compute the logarithm with `np.log1p`, which never forms 1 + r / m.",
)
def every_second(s):
    got, what = value(s, SECOND)
    expect.close(got, exact_value(*DEPOSIT, SECOND), kind="closed_form", what=what)


@check(
    "An array of frequencies gives an array of values",
    concept="ds.numpy_vectorisation",
    feedback="NumPy arithmetic works element by element, so the same expression that handles one frequency "
    "handles an array of them. Convert `m` with `np.asarray(m, dtype=float)` rather than looping, and return "
    "an array with one value per frequency.",
)
def vectorised(s):
    frequencies = np.array([1, 4, 52, 365, 8_760])
    got = s.call("compound_value", *DEPOSIT, frequencies)
    expect.true(isinstance(got, np.ndarray) and got.shape == frequencies.shape,
                f"`compound_value(1_000_000, 0.04, 10, np.array([1, 4, 52, 365, 8760]))` should return an array of "
                f"shape (5,), but it returned {short(got)}.")
    for m, v in zip(frequencies, got):
        expect.close(float(v), exact_value(*DEPOSIT, m), kind="closed_form", what=f"compound_value(...)[m = {m}]")


@check(
    "A trillion and a quintillion periods a year reach the continuous limit",
    category="edge",
    concept="calc.limits",
    feedback="As m grows, the value approaches the principal times e to the rate times years, from below. If your "
    "value falls back towards the principal at huge m, 1 + r / m has rounded to exactly 1: keep the small "
    "quantity r / m separate with `np.log1p`.",
)
def huge_m(s):
    limit = s.call("continuous_value", *DEPOSIT)
    for m in (10**12, 10**15, 10**18):
        got, what = value(s, m)
        expect.close(got, exact_value(*DEPOSIT, m), kind="closed_form", what=what)
        expect.true(float(got) <= float(limit) * (1 + 1e-12),
                    f"`{what}` is {float(got):,.6f}, above the continuous value {float(limit):,.6f}. No finite frequency "
                    "can exceed the limit.")


@check(
    "Negative rates are inside the domain; rates at or below -m are not",
    category="edge",
    concept="calc.functions",
    feedback="The growth factor 1 + rate / m must be positive. Negative rates are allowed (a deposit that charges "
    "half a per cent a year shrinks), but at rate = -m each period wipes out the balance and below it the "
    "formula has no meaning: raise `ValueError` there, including when only some frequencies in an array are affected.",
)
def domain(s):
    got, what = value(s, 12, rate=-0.005)
    expect.close(got, exact_value(1_000_000, -0.005, 10, 12), kind="closed_form", what=what)
    got, what = value(s, 1, rate=-0.5)
    expect.close(got, exact_value(1_000_000, -0.5, 10, 1), kind="closed_form", what=what)
    fn = s.fn("compound_value")
    expect.raises(ValueError, fn, 1_000_000, -12.0, 10, 12, what="compound_value(1_000_000, -12.0, 10, 12)")
    expect.raises(ValueError, fn, 1_000_000, -3.0, 10, 2, what="compound_value(1_000_000, -3.0, 10, 2)")
    expect.raises(ValueError, fn, 1_000_000, -1.5, 10, np.array([1, 12]),
                  what="compound_value(1_000_000, -1.5, 10, np.array([1, 12]))")
    expect.raises(ValueError, s.fn("continuous_rate"), -2.0, 2, what="continuous_rate(-2.0, 2)")


@check(
    "continuous_value is the limit, and no frequency exceeds it",
    concept="calc.limits",
    feedback="The limit of (1 + r/m) to the mT as m grows is e to the rT, so the continuous value is the principal "
    "times exp(rate times years). Because 1 + x is never more than e to the x, every finite frequency gives "
    "less, for negative rates as well as positive ones.",
)
def limit(s):
    for principal, rate, years in [DEPOSIT, (250_000, -0.01, 7), (5_000_000, 0.0825, 3.5)]:
        got = s.call("continuous_value", principal, rate, years)
        expect.close(got, float(Decimal(principal) * (Decimal(rate) * Decimal(years)).exp()), kind="closed_form",
                     what=f"continuous_value({principal:_}, {rate}, {years})")
        for m in (1, 12, 365):
            below = s.call("compound_value", principal, rate, years, m)
            expect.true(float(below) <= float(got) * (1 + 1e-12),
                        f"`compound_value({principal:_}, {rate}, {years}, {m})` is above `continuous_value`, which is impossible.")


@check(
    "continuous_rate and periodic_rate convert both ways",
    concept="calc.exp_log",
    feedback="Two rates are equivalent when they grow money by the same factor in a year: (1 + r/m) to the m equals "
    "e to the r_c. Taking logarithms gives r_c = m ln(1 + r/m); taking exponentials gives r = m(e to the r_c/m, "
    "minus 1). Converting one way and back must return the rate you started with.",
)
def conversions(s):
    for rate, m in [(0.05, 1), (0.04, 2), (0.06, 12), (0.0825, 365), (-0.004, 12)]:
        expect.close(s.call("continuous_rate", rate, m), exact_continuous_rate(rate, m), kind="closed_form",
                     what=f"continuous_rate({rate}, {m})")
        expect.close(s.call("periodic_rate", rate, m), exact_periodic_rate(rate, m), kind="closed_form",
                     what=f"periodic_rate({rate}, {m})")
        back = s.call("periodic_rate", s.call("continuous_rate", rate, m), m)
        expect.close(back, rate, kind="closed_form", what=f"periodic_rate(continuous_rate({rate}, {m}), {m})")


@check(
    "The conversions stay accurate at huge frequencies, and accept arrays",
    category="numerical",
    concept="calc.exp_log",
    feedback="For large m, both conversions approach the continuous rate itself. `m * np.log(1 + r / m)` and "
    "`m * (np.exp(r / m) - 1)` lose digits there, because 1 + r/m and e to the r/m round towards exactly 1; "
    "`np.log1p` and `np.expm1` keep them.",
)
def conversions_huge(s):
    for m in (SECOND, 10**12, 10**18):
        expect.close(s.call("continuous_rate", 0.04, m), exact_continuous_rate(0.04, m), kind="closed_form",
                     what=f"continuous_rate(0.04, {m:_})")
        expect.close(s.call("periodic_rate", 0.04, m), exact_periodic_rate(0.04, m), kind="closed_form",
                     what=f"periodic_rate(0.04, {m:_})")
    got = s.call("continuous_rate", 0.04, np.array([1, 12, 365]))
    expect.true(isinstance(got, np.ndarray) and got.shape == (3,),
                f"`continuous_rate(0.04, np.array([1, 12, 365]))` should return an array of three rates, but it returned {short(got)}.")
    for m, v in zip((1, 12, 365), got):
        expect.close(float(v), exact_continuous_rate(0.04, m), kind="closed_form", what=f"continuous_rate(0.04, ...)[m = {m}]")


@check(
    "compounding_figure: values on a log axis with the limit as a line",
    concept="ds.matplotlib_basics",
    feedback="Return the Figure itself. Plot the values against the frequencies on one axes, set "
    "`ax.set_xscale(\"log\")` so that one and thirty-one million fit on the same chart, draw the continuous value "
    "with `ax.axhline`, and give the chart a title and both axes labels.",
)
def figure(s):
    frequencies = [1, 12, 365, 8_760, SECOND]
    fig = s.call("compounding_figure", *DEPOSIT, frequencies)
    expect.true(hasattr(fig, "axes") and hasattr(fig, "savefig"),
                f"`compounding_figure(...)` should return a matplotlib Figure, but it returned {short(fig)}.")
    expect.true(len(fig.axes) >= 1, "The figure has no axes.")
    ax = fig.axes[0]
    expect.true(ax.get_xscale() == "log", f"The x-axis scale is '{ax.get_xscale()}'; it should be 'log'.")
    want = np.array([exact_value(*DEPOSIT, m) for m in frequencies])
    # Lines (ax.plot, ax.semilogx) and points (ax.scatter) both count as plotting the values.
    series = [(np.asarray(line.get_xdata(), dtype=float), np.asarray(line.get_ydata(), dtype=float)) for line in ax.lines]
    series += [(np.asarray(c.get_offsets(), dtype=float)[:, 0], np.asarray(c.get_offsets(), dtype=float)[:, 1])
               for c in ax.collections if np.asarray(c.get_offsets()).shape == (len(frequencies), 2)]
    curve = [ys for xs, ys in series if len(ys) == len(frequencies) and np.allclose(xs, frequencies)]
    expect.true(bool(curve), "No line on the axes plots one value at each frequency against the frequencies.")
    expect.true(np.allclose(curve[0], want, rtol=0, atol=0.005),
                "The plotted values do not match the deposit's value at each frequency, to the penny.")
    level = float(np.exp(0.4) * 1_000_000)
    # A horizontal line from ax.axhline (a Line2D) or ax.hlines (a LineCollection).
    heights = [np.asarray(line.get_ydata(), dtype=float) for line in ax.lines]
    heights += [np.asarray(segment, dtype=float)[:, 1] for c in ax.collections if hasattr(c, "get_segments")
                for segment in c.get_segments() if len(segment)]
    flat = [ys for ys in heights if len(ys) and np.allclose(ys, level, rtol=0, atol=0.005)]
    expect.true(bool(flat), "No horizontal line sits at the continuous value, GBP 1,491,824.70.")
    expect.true(bool(chart_title(ax)) and bool(ax.get_xlabel()) and bool(ax.get_ylabel()),
                "Give the chart a title and label both axes.")
