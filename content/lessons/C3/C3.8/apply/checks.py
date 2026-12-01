import copy

import pandas as pd

import aldermoor_model as am
from qcheck import check, expect, short

BASE = {"growth": 0.06, "ebitda_margin": 0.225, "da_pct": 0.049, "capex_pct": 0.045, "nwc_pct": 0.067,
        "tax_rate": 0.245, "wacc": 0.085, "terminal_growth": 0.03}  # research's base case, as published

RANGES = {"growth": (0.03, 0.09), "ebitda_margin": (0.20, 0.25), "capex_pct": (0.035, 0.055),
          "wacc": (0.075, 0.095), "terminal_growth": (0.02, 0.04)}


def with_one(driver, value):
    drivers = dict(BASE)
    drivers[driver] = value
    return am.value_per_share(drivers)


def bisect(f, low, high):
    """Independent root finder: plain bisection to full precision."""
    f_low = f(low)
    for _ in range(200):
        mid = (low + high) / 2
        if (f(mid) > 0) == (f_low > 0):
            low, f_low = mid, f(mid)
        else:
            high = mid
    return (low + high) / 2


def tornado_of(s, base, ranges, model=am.value_per_share, label="tornado(value_per_share, BASE, ranges)"):
    table = s.call("tornado", model, base, ranges)
    expect.is_type(table, pd.DataFrame, what=label)
    expect.true(list(table.columns) == ["low_value", "high_value", "swing"],
                f"`{label}` should have the columns low_value, high_value and swing, but it has {short(list(table.columns))}.")
    return table


@check("Aldermoor's tornado: each driver at its low and high input, the others at base", concept="val.value_drivers",
       feedback="Each row values the model twice, changing one driver and leaving every other at its base value. "
       "If later rows are wrong while the first is right, earlier drivers were left at their extremes: build a "
       "new dict for every valuation instead of changing one dict in place.")
def aldermoor(s):
    table = tornado_of(s, dict(BASE), dict(RANGES))
    for driver, (low, high) in RANGES.items():
        expect.true(driver in table.index, f"The tornado has no row for {driver}.")
        expect.close(table.loc[driver, "low_value"], with_one(driver, low), rel=1e-9, what=f'tornado(...).loc["{driver}", "low_value"]')
        expect.close(table.loc[driver, "high_value"], with_one(driver, high), rel=1e-9, what=f'tornado(...).loc["{driver}", "high_value"]')


@check("The tornado is ranked by swing, largest first, and the swing is a distance", concept="val.value_drivers",
       feedback="For the WACC and capex the high input gives the lower value, so the swing must be the absolute "
       "difference. Then sort the rows by it, largest first: the order is the point of the chart.")
def ranked(s):
    table = tornado_of(s, dict(BASE), dict(RANGES))
    expected = sorted(RANGES, key=lambda d: -abs(with_one(d, RANGES[d][1]) - with_one(d, RANGES[d][0])))
    expect.equal(list(table.index), expected, what="the order of the tornado's rows")
    for driver in RANGES:
        expect.close(table.loc[driver, "swing"], abs(with_one(driver, RANGES[driver][1]) - with_one(driver, RANGES[driver][0])),
                     rel=1e-9, what=f'tornado(...).loc["{driver}", "swing"]')


@check("tornado does not change base", category="quality", concept="py.functions",
       feedback="`drivers = base` does not copy a dict; it gives it a second name. Build each valuation's drivers "
       "with `{**base, driver: value}` or `dict(base)` so that the caller's base case survives.")
def no_mutation_tornado(s):
    s.expect_no_mutation("tornado", am.value_per_share, dict(BASE), copy.deepcopy(RANGES))


@check("tornado works for another model, including a driver that does not move it", category="edge", concept="val.value_drivers",
       feedback="Nothing about Aldermoor belongs inside the function: it values whatever `model` it is given. A "
       "driver with no effect has a swing of zero and belongs at the bottom.")
def other_model(s):
    def toy(d):
        return 3.0 * d["a"] - 10.0 * d["b"] + 0.0 * d["c"]
    table = tornado_of(s, {"a": 1.0, "b": 1.0, "c": 1.0}, {"c": (0.0, 5.0), "a": (0.0, 2.0), "b": (0.5, 1.5)},
                       model=toy, label="tornado(toy, base, ranges)")
    expect.equal(list(table.index), ["b", "a", "c"], what="the order of tornado(toy, ...)'s rows")
    expect.close(table.loc["b", "swing"], 10.0, rel=1e-9, what='tornado(toy, ...).loc["b", "swing"]')
    expect.close(table.loc["c", "swing"], 0.0, tol=1e-12, what='tornado(toy, ...).loc["c", "swing"]')


@check("break_even: Aldermoor loses money above a WACC of about 9.46%", concept="val.value_drivers",
       feedback="Find the WACC at which the model's value equals the price, every other driver at base: the root "
       "of value minus price, between `low` and `high`. `scipy.optimize.brentq` finds it.")
def wacc_break_even(s):
    actual = s.call("break_even", am.value_per_share, dict(BASE), "wacc", am.PRICE, 0.07, 0.12)
    expected = bisect(lambda w: with_one("wacc", w) - am.PRICE, 0.07, 0.12)
    expect.close(actual, expected, kind="numerical", what='break_even(value_per_share, BASE, "wacc", PRICE, 0.07, 0.12)')


@check("break_even: and below an EBITDA margin of about 19.85%", concept="val.value_drivers")
def margin_break_even(s):
    actual = s.call("break_even", am.value_per_share, dict(BASE), "ebitda_margin", am.PRICE, 0.10, 0.25)
    expected = bisect(lambda m: with_one("ebitda_margin", m) - am.PRICE, 0.10, 0.25)
    expect.close(actual, expected, kind="numerical", what='break_even(value_per_share, BASE, "ebitda_margin", PRICE, 0.10, 0.25)')


@check("break_even raises ValueError when the price is not crossed in the range", category="edge", concept="val.value_drivers",
       feedback="Compare the sign of value minus price at `low` and at `high` before searching. If they agree, the "
       "range holds no break-even and the function should say so with a `ValueError`.")
def not_crossed(s):
    expect.raises(ValueError, s.fn("break_even"), am.value_per_share, dict(BASE), "terminal_growth", am.PRICE, 0.025, 0.045,
                  what='break_even(value_per_share, BASE, "terminal_growth", PRICE, 0.025, 0.045)')


@check("break_even does not change base, and works for another model", category="quality", concept="py.functions")
def break_even_clean(s):
    s.expect_no_mutation("break_even", am.value_per_share, dict(BASE), "growth", am.PRICE, 0.0, 0.08)
    actual = s.call("break_even", lambda d: 2.0 * d["x"] + d["y"], {"x": 1.0, "y": 4.0}, "x", 10.0, 0.0, 10.0)
    expect.close(actual, 3.0, kind="numerical", what='break_even(lambda d: 2 * d["x"] + d["y"], {"x": 1, "y": 4}, "x", 10.0, 0.0, 10.0)')


@check("Your script leaves research's base case as it found it", category="quality", concept="py.functions",
       feedback="After your file has run, `aldermoor_model.BASE` must still hold the published base case. A "
       "function that writes into the dict it was given changes it for every later caller, including the next "
       "valuation in the same loop.")
def base_untouched(s):
    expect.true(am.BASE == BASE, "After your file ran, `aldermoor_model.BASE` no longer holds the base case: something "
                f"changed it to {short(am.BASE)}.")
