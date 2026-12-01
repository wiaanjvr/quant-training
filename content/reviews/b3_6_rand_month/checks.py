import math

from qcheck import check, expect


@check("A month and a year from a day", concept="prob.standard_deviation",
       feedback="Variances of independent days add, so the variance over h days is h times a day's and the standard "
       "deviation is the square root of h times. Multiplying by h itself scales the standard deviation like a mean.")
def scaling(s):
    for days in (21, 252):
        expect.close(s.call("horizon_sd", 0.0093, days), 0.0093 * math.sqrt(days), kind="closed_form", what=f"horizon_sd(0.0093, {days})")


@check("One day is one day, and four times the days doubles the spread", category="edge", concept="prob.standard_deviation",
       feedback="At one day the rule returns the daily figure itself. Quadrupling the horizon multiplies the variance by "
       "four and the standard deviation by two.")
def edges(s):
    expect.close(s.call("horizon_sd", 0.0093, 1), 0.0093, kind="closed_form", what="horizon_sd(0.0093, 1)")
    expect.close(s.call("horizon_sd", 0.0093, 84) / s.call("horizon_sd", 0.0093, 21), 2.0, kind="closed_form",
                 what="horizon_sd(0.0093, 84) / horizon_sd(0.0093, 21)")


@check("The deposit's spread in dollars", concept="prob.variance",
       feedback="The dollar value is amount x rate x (1 + R): a constant times R plus a constant. Its standard deviation "
       "is the constant times sd(R); adding a constant changes nothing.")
def dollars(s):
    month = 0.0093 * math.sqrt(21)
    expect.close(s.call("usd_sd", 40_000_000, 0.0570, month), 40_000_000 * 0.0570 * month, kind="closed_form",
                 what="usd_sd(40_000_000, 0.0570, horizon_sd(0.0093, 21))")
    expect.close(s.call("usd_sd", 5_000_000, 1.25, 0.02), 125_000.0, kind="closed_form", what="usd_sd(5_000_000, 1.25, 0.02)")
