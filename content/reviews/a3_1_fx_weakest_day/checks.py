import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

DATES = ["2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30"]
RATES = np.array(
    [
        [1.0641, 1.2290, 0.05712],
        [1.0618, 1.2315, 0.05698],
        [1.0655, 1.2271, 0.05701],
        [1.0662, 1.2288, 0.05731],
        [1.0677, 1.2307, 0.05705],
    ]
)


def answer(s, dates, rates, what="weakest_days(dates, rates)"):
    try:
        result = s.call("weakest_days", dates, rates)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise
    expect.true(
        isinstance(result, list),
        f"`{what}` should return a list, but it returned {short(result)} ({type(result).__name__}). "
        "`.tolist()` turns an array into a list.",
    )
    return [str(item) for item in result], result


@check(
    "One date for each currency: the day of its lowest rate",
    concept="ds.numpy_indexing",
    feedback="`np.argmin(rates, axis=0)` gives the row of each column's minimum. Those row numbers, used "
    "as an index on `np.array(dates)`, are the dates.",
)
def small(s):
    result, raw = answer(s, DATES, RATES)
    expect.equal(result, ["2026-10-27", "2026-10-28", "2026-10-27"], what="weakest_days(dates, rates)")
    expect.true(all(type(item) is str for item in raw), "Each date in the list should be plain text (str).")


@check(
    "The minimum is taken down the days, one per currency",
    concept="ds.numpy_aggregation",
    feedback="The axis you name disappears. Down the days, `axis=0`, leaves one answer per currency; "
    "across the currencies, `axis=1`, leaves one per day; no axis at all gives one position in the "
    "flattened array.",
)
def three_years(s):
    with open("fx_rates.csv", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    currencies = ["EUR", "GBP", "ZAR"]
    dates = sorted({row["date"] for row in rows})
    cells = {(row["date"], row["currency"]): float(row["usd_per_unit"]) for row in rows}
    rates = np.array([[cells[(date, currency)] for currency in currencies] for date in dates])
    expected = []
    for j in range(len(currencies)):
        column = [cells[(date, currencies[j])] for date in dates]
        expected.append(dates[column.index(min(column))])
    result, _ = answer(s, dates, rates)
    expect.equal(len(result), 3, what="len(weakest_days(dates, rates))")
    expect.equal(result, expected, what="weakest_days(dates, rates) for EUR, GBP and ZAR")


@check(
    "A low that occurs twice gives the earliest date",
    category="edge",
    concept="ds.numpy_indexing",
    feedback="`np.argmin` returns the first position of the minimum when it occurs more than once, which "
    "is the earliest date because the rows are in date order.",
)
def ties(s):
    rates = np.array([[0.0571, 1.2290], [0.0569, 1.2280], [0.0573, 1.2295], [0.0569, 1.2280]])
    result, _ = answer(s, DATES[:4], rates)
    expect.equal(result, ["2026-10-27", "2026-10-27"], what="weakest_days(dates, rates) with a repeated low")


@check(
    "One currency, or a single day, still gives a list",
    category="edge",
    concept="ds.numpy_aggregation",
)
def thin(s):
    result, _ = answer(s, DATES, RATES[:, 2:3], "weakest_days(dates, rates[:, 2:3])")
    expect.equal(result, ["2026-10-27"], what="weakest_days(dates, rates[:, 2:3])")
    result, _ = answer(s, DATES[:1], RATES[:1], "weakest_days(dates[:1], rates[:1])")
    expect.equal(result, ["2026-10-26"] * 3, what="weakest_days(dates[:1], rates[:1])")
