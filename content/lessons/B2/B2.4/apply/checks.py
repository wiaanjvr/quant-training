import csv
import math
from datetime import date, timedelta

import numpy as np
import pandas as pd

from qcheck import check, expect, short


def load(currency, tenor):
    """Published yields with the standard library only, as a sorted list of (date, yield)."""
    with open("yield_curves.csv", encoding="utf-8", newline="") as handle:
        rows = [(date.fromisoformat(r["date"]), float(r["yield"])) for r in csv.DictReader(handle)
                if r["currency"] == currency and r["tenor"] == tenor]
    return sorted(rows)


def step_path(currency, tenor):
    """(day, rate) for every calendar day from the first date to the day before the last."""
    rows = load(currency, tenor)
    path, i, day = [], 0, rows[0][0]
    while day < rows[-1][0]:
        while i + 1 < len(rows) and rows[i + 1][0] <= day:
            i += 1
        path.append((day, rows[i][1]))
        day += timedelta(days=1)
    return path


GBP = step_path("GBP", "3M")
CURVES = pd.read_csv("yield_curves.csv", parse_dates=["date"])


def their_rates(s, currency="GBP", tenor="3M"):
    got = s.call("rates_in_force", CURVES.copy(), currency, tenor)
    expect.true(isinstance(got, pd.Series), f"`rates_in_force(curves, '{currency}', '{tenor}')` should return a Series, but it returned {short(got)}.")
    return got


def as_series(path):
    return pd.Series([r for _, r in path], index=pd.to_datetime([d for d, _ in path]))


@check(
    "rates_in_force: every calendar day, weekends at Friday's rate",
    concept="ds.scipy_interpolate",
    feedback="The account pays a rate on every calendar day, so the series needs every day from the first date to "
    "the day before the last, 1,094 of them. On a day with no published rate, the rate in force is the latest one "
    "published before it: forward-fill, do not interpolate.",
)
def calendar(s):
    got = their_rates(s)
    want = as_series(GBP)
    expect.true(len(got) == len(want), f"`rates_in_force(curves, 'GBP', '3M')` has {len(got)} days; it should have {len(want)}.")
    expect.true(pd.DatetimeIndex(got.index).equals(pd.DatetimeIndex(want.index)),
                "`rates_in_force(curves, 'GBP', '3M')` should be indexed by every calendar day from 1 November 2023 to "
                "29 October 2026.")
    for day in ("2023-11-04", "2023-11-05", "2026-10-25", "2024-06-12"):
        expect.close(float(got.loc[day]), float(want.loc[day]), kind="rate", what=f"rates_in_force(...).loc['{day}']")


@check(
    "accumulated_rate: the area under a step function",
    concept="ds.numpy_aggregation",
    feedback="Each day the rate is constant, so its contribution to the integral is the rate times one day, which is "
    "1 / basis of a year. The accumulated rate is the sum of those rectangles.",
)
def accumulated(s):
    want = math.fsum(r for _, r in GBP) / 365
    expect.close(s.call("accumulated_rate", as_series(GBP), 365), want, kind="closed_form", what="accumulated_rate(rates, 365)")
    expect.close(s.call("accumulated_rate", pd.Series([0.05] * 360), 360), 0.05, kind="closed_form",
                 what="accumulated_rate(a year of 5% on a 360-day basis, 360)")


@check(
    "running_accumulation: its slope is the rate",
    concept="calc.fundamental_theorem",
    feedback="The running total grows each day by that day's rate over the basis, so its day-to-day differences, "
    "times the basis, give back the rates: the derivative of an accumulation is the rate. Its last value is the "
    "whole accumulated rate.",
)
def running(s):
    rates = as_series(GBP)
    got = s.call("running_accumulation", rates, 365)
    expect.true(isinstance(got, pd.Series) and len(got) == len(rates),
                f"`running_accumulation(rates, 365)` should be a Series with one value per day, but it is {short(got)}.")
    recovered = np.diff(np.asarray(got, dtype=float)) * 365
    expect.true(np.allclose(recovered, rates.to_numpy()[1:], rtol=0, atol=1e-12),
                "The daily differences of `running_accumulation(rates, 365)`, times 365, do not give back the rates.")
    expect.close(float(np.asarray(got)[0]), rates.iloc[0] / 365, kind="closed_form", what="running_accumulation(rates, 365) on the first day")
    expect.close(float(np.asarray(got)[-1]), math.fsum(rates) / 365, kind="closed_form", what="running_accumulation(rates, 365) on the last day")


@check(
    "interest: compounded daily, continuously and not at all",
    concept="calc.exp_log",
    feedback="Daily: the balance grows by a factor of (1 + rate / basis) each day, so the interest is the principal "
    "times the product of the factors, minus one. Continuous: the principal times e to the accumulated rate, minus "
    "one. Simple: the principal times the accumulated rate.",
)
def amounts(s):
    rates = as_series(GBP)
    got = s.call("interest", 2_000_000, rates, 365)
    expect.true(isinstance(got, dict) and set(got) == {"daily", "continuous", "simple"},
                f"`interest(2_000_000, rates, 365)` should be a dict with the keys 'daily', 'continuous' and 'simple', but it is {short(got)}.")
    integral = math.fsum(r for _, r in GBP) / 365
    growth = 1.0
    for _, r in GBP:
        growth *= 1 + r / 365
    expect.close(got["daily"], 2_000_000 * (growth - 1), kind="money", what="interest(2_000_000, rates, 365)['daily']")
    expect.close(got["continuous"], 2_000_000 * math.expm1(integral), kind="money", what="interest(2_000_000, rates, 365)['continuous']")
    expect.close(got["simple"], 2_000_000 * integral, kind="money", what="interest(2_000_000, rates, 365)['simple']")


@check(
    "A dollar account on a 360-day basis",
    category="edge",
    concept="calc.integral",
    feedback="USD money-market rates accrue on ACT/360, so each calendar day is 1/360 of a year at the rate. Nothing "
    "in your functions should assume sterling or 365.",
)
def dollars(s):
    usd = step_path("USD", "3M")
    rates = their_rates(s, "USD", "3M")
    expect.close(float(np.asarray(rates)[400]), usd[400][1], kind="rate", what="rates_in_force(curves, 'USD', '3M') on its 401st day")
    expect.close(s.call("accumulated_rate", as_series(usd), 360), math.fsum(r for _, r in usd) / 360, kind="closed_form",
                 what="accumulated_rate(USD rates, 360)")


@check(
    "trapezoid_accumulation: straight lines between published rates",
    concept="calc.numerical_integration",
    feedback="Apply the trapezoid rule to the published points alone, with each date's time measured in calendar "
    "days from the first date, divided by the basis. It assumes the rate moves in a straight line from Friday to "
    "Monday, which the account never pays, so it differs slightly from the step-function integral.",
)
def trapezoid(s):
    rows = load("GBP", "3M")
    times = [(d - rows[0][0]).days / 365 for d, _ in rows]
    want = math.fsum((times[i + 1] - times[i]) * (rows[i][1] + rows[i + 1][1]) / 2 for i in range(len(rows) - 1))
    got = s.call("trapezoid_accumulation", CURVES.copy(), "GBP", "3M", 365)
    expect.close(got, want, kind="closed_form", what="trapezoid_accumulation(curves, 'GBP', '3M', 365)")
    step = math.fsum(r for _, r in GBP) / 365
    expect.true(abs(got - step) > 1e-6, "The trapezoid rule should differ from the step-function integral by a few "
                "hundred-thousandths, because it moves the rate across weekends.")


@check(
    "RECONCILED: the treatment that matches the bank",
    concept="calc.integral",
    feedback="Compare each treatment's interest with the bank's GBP 271,924.71. The account credits interest every "
    "day, so the interest earns interest; only one treatment does that day by day.",
)
def reconciled(s):
    expect.equal(s.var("RECONCILED"), "daily", what="RECONCILED")


@check(
    "curves is not modified",
    category="quality",
    concept="ds.numpy_aggregation",
    feedback="Select and reindex into new objects. Setting an index or sorting `curves` in place changes the "
    "caller's table.",
)
def untouched(s):
    s.expect_no_mutation("rates_in_force", CURVES.copy(), "GBP", "3M")
    s.expect_no_mutation("trapezoid_accumulation", CURVES.copy(), "GBP", "3M", 365)
