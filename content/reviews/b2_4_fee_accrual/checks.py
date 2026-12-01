from datetime import date

from qcheck import check, expect

DATES = ["2025-12-31", "2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30"]
VALUES = [2_000_000.0, 2_040_000.0, 2_010_000.0, 2_085_000.0, 2_120_000.0]


def widths(dates):
    days = [date.fromisoformat(d) for d in dates]
    return [(b - a).days / 365 for a, b in zip(days, days[1:])]


@check("Each interval charged at its opening value", concept="calc.integral",
       feedback="The left sum multiplies each interval's length in years (its days over 365) by the value at its start, "
       "adds them up and applies the annual rate.")
def left(s):
    want = 0.0075 * sum(w * v for w, v in zip(widths(DATES), VALUES[:-1]))
    expect.close(s.call("fee_left", DATES, VALUES, 0.0075), want, kind="money", what="fee_left(dates, values, 0.0075)")


@check("Each interval charged at the average of its ends", concept="calc.numerical_integration",
       feedback="The trapezoid rule multiplies each interval's length by the average of the values at its two ends. "
       "Intervals have different lengths (February is short), so use each one's own days.")
def trapezoid(s):
    want = 0.0075 * sum(w * (a + b) / 2 for w, a, b in zip(widths(DATES), VALUES, VALUES[1:]))
    expect.close(s.call("fee_trapezoid", DATES, VALUES, 0.0075), want, kind="money", what="fee_trapezoid(dates, values, 0.0075)")


@check("A constant value gives the same fee either way", category="edge", concept="calc.integral",
       feedback="With a flat value the area under the line is value times time, whatever rule is used, and the fee is "
       "rate times value times years.")
def constant(s):
    dates, values = ["2026-01-01", "2026-07-02", "2027-01-01"], [1_500_000.0] * 3
    want = 0.0075 * 1_500_000 * 365 / 365
    expect.close(s.call("fee_left", dates, values, 0.0075), want, kind="money", what="fee_left(a flat year)")
    expect.close(s.call("fee_trapezoid", dates, values, 0.0075), want, kind="money", what="fee_trapezoid(a flat year)")
