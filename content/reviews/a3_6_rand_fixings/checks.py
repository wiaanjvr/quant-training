import math

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect

FILLED = ["2026-07-14", "2026-07-29", "2026-08-05", "2026-08-06", "2026-09-08", "2026-09-09"]
CARRIED = {"2026-07-14": 0.06378, "2026-07-29": 0.063213, "2026-08-05": 0.061932, "2026-09-08": 0.060933}


def fixings():
    return pd.read_csv("zar_fixings_2026q3.csv", parse_dates=["date"]).set_index("date")["usd_per_unit"]


def result_of(s, series, *args):
    result = s.call("fill_fixings", series, *args)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`fill_fixings(fixings)` should return a tuple `(filled, filled_days)`, but it returned a {type(result).__name__}.")
    filled, days = result
    if not isinstance(filled, pd.Series):
        raise CheckFailed(f"`fill_fixings(fixings)[0]` should be a Series, but it is a {type(filled).__name__}.")
    return filled, days


@check(
    "A rate for every one of the quarter's 66 business days",
    concept="ds.missing_data",
    feedback="Five days have no row at all, so they are not NaN, they are absent. Reindex to "
    "`pd.bdate_range(first, last)` so that every business day has a place, and a missing one shows as NaN.",
)
def calendar(s):
    filled, _ = result_of(s, fixings())
    expect.equal(len(filled), 66, what="len(fill_fixings(fixings)[0])")
    expect.true(
        isinstance(filled.index, pd.DatetimeIndex) and pd.Timestamp("2026-07-14") in filled.index,
        "`fill_fixings(fixings)[0]` should be indexed by every business day, 14 July 2026 included.",
    )


@check(
    "Gaps carried forward for at most two days, and every filled day listed",
    concept="ds.imputation",
    feedback="`ffill(limit=2)` carries the last fixing into at most two days after it; in the four-day outage "
    "in September the last two days stay NaN for Camille. The list is the days missing before the fill and "
    "present after it.",
)
def policy(s):
    filled, days = result_of(s, fixings())
    for day, rate in CARRIED.items():
        if pd.Timestamp(day) not in filled.index:
            raise CheckFailed(
                f"`fill_fixings(fixings)[0]` has no value for {day}, a business day with no row in the file. "
                "Every business day from the first to the last needs a place before it can be filled."
            )
        expect.close(float(filled.loc[day]), rate, tol=1e-9, what=f'fill_fixings(fixings)[0]["{day}"]')
    left = [str(day.date()) for day in filled.index[filled.isna()]]
    expect.equal(left, ["2026-09-10", "2026-09-11"], what="the days still missing after the fill")
    try:
        listed = [str(pd.Timestamp(day).date()) for day in days]
    except (TypeError, ValueError):
        raise CheckFailed("`fill_fixings(fixings)[1]` should be a list of dates.") from None
    expect.equal(listed, FILLED, what="the days in fill_fixings(fixings)[1]")


@check(
    "Nothing filled backwards, the limit respected, and the input unchanged",
    category="edge",
    concept="ds.imputation",
    feedback="A day before the first published fixing has no fixing to carry, and borrowing the next one is "
    "using a rate that did not yet exist. Use `ffill`, pass `limit` through, and reindex a copy rather than "
    "the Series you were given.",
)
def edges(s):
    days = pd.DatetimeIndex(["2026-07-01", "2026-07-02", "2026-07-03", "2026-07-06", "2026-07-07", "2026-07-08", "2026-07-09"])
    series = pd.Series([np.nan, 0.0610, np.nan, np.nan, np.nan, 0.0620, 0.0621], index=days, name="usd_per_unit")
    before = series.copy()
    filled, listed = result_of(s, series, 1)
    expect.true(series.equals(before), "`fill_fixings` changed the Series it was given.")
    values = [None if math.isnan(v) else round(float(v), 6) for v in filled.to_numpy(dtype=float)]
    expect.equal(values, [None, 0.061, 0.061, None, None, 0.062, 0.0621], what="fill_fixings(fixings, 1)[0] (as a list)")
    expect.equal(len(listed), 1, what="len(fill_fixings(fixings, 1)[1])")
