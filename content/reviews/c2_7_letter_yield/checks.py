import math

from qcheck import check, expect

DIVS = {2022: 1.38, 2023: 1.45, 2024: 1.52, 2025: 1.60}


@check("A February letter uses the dividend of two years earlier", concept="fin.point_in_time_fundamentals",
       feedback="On 16 February 2026 the FY2025 accounts, and the dividend declared with them, were two weeks away. "
       "The latest known year was FY2024.")
def february(s):
    s.expect_call("letter_yield", DIVS, 56.10, "2026-02-16", returns=1.52 / 56.10)


@check("From 1 March the new year's dividend is known", concept="fin.point_in_time_fundamentals",
       feedback="FY t is known from 1 March of year t + 1, including on 1 March itself, whatever day of the week it is.")
def march(s):
    s.expect_call("letter_yield", DIVS, 57.00, "2026-03-01", returns=1.60 / 57.00)
    s.expect_call("letter_yield", DIVS, 54.00, "2025-12-31", returns=1.52 / 54.00)


@check("A leap day is still February", category="edge", concept="fin.point_in_time_fundamentals",
       feedback="29 February comes before 1 March: on 29 February 2024 the latest known year was FY2022.")
def leap_day(s):
    s.expect_call("letter_yield", DIVS, 50.00, "2024-02-29", returns=1.38 / 50.00)


@check("A year missing from the dividends gives NaN", category="edge", concept="fin.point_in_time_fundamentals",
       feedback="If the known year has no dividend in the record, the yield cannot be computed: return float('nan').")
def missing(s):
    value = s.call("letter_yield", DIVS, 40.00, "2023-02-01")
    expect.true(isinstance(value, float) and math.isnan(value), f"`letter_yield(dividends, 40.0, '2023-02-01')` should be nan; it is {value!r}.")
