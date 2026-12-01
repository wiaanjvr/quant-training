import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short


def rates(currency):
    fx = pd.read_csv("fx_rates.csv", parse_dates=["date"])
    return fx[fx["currency"] == currency].set_index("date")["usd_per_unit"]


def dates_of(s, series, what, *args):
    result = s.call("suspect_dates", series, *args)
    expect.true(isinstance(result, list), f"`{what}` should return a list of dates, but it returned {short(result)}.")
    try:
        return [pd.Timestamp(day).strftime("%Y-%m-%d") for day in result]
    except (TypeError, ValueError):
        raise CheckFailed(f"`{what}` should return a list of dates, but it returned {short(result)}.") from None


@check(
    "The rand keyed ten times too large is caught going in and coming out",
    concept="ds.outlier_rules",
    feedback="A bad rate makes two extreme changes. Score them against the median and 1.4826 x the median "
    "absolute deviation of the changes: one +900% change barely moves either, so the -90% change back is "
    "extreme too. A mean and a standard deviation would let it through.",
)
def both_legs(s):
    zar = rates("ZAR")
    zar.loc["2026-10-08"] = 0.5955
    expect.equal(dates_of(s, zar, "suspect_dates(as_used)"), ["2026-10-08", "2026-10-09"], what="suspect_dates(as_used)")


@check(
    "Three years of clean euro rates give nothing to check",
    category="edge",
    concept="ds.robust_summaries",
    feedback="On clean rates no daily change comes near 10 robust standard deviations. If dates appear, check "
    "the 1.4826 and that the spread is the median of the absolute deviations from the median change.",
)
def clean_currency(s):
    expect.equal(dates_of(s, rates("EUR"), 'suspect_dates(eur)'), [], what='suspect_dates(eur)')


@check(
    "A rate keyed ten times too small, and a missing rate, in the same file",
    category="edge",
    concept="ds.outlier_rules",
    feedback="A rate divided by ten is the mirror image: -90% in, +900% out. A missing rate gives missing "
    "changes on its own day and the next, and a missing change is never suspect.",
)
def too_small_and_missing(s):
    gbp = rates("GBP")
    gbp.loc["2025-03-12"] = round(gbp.loc["2025-03-12"] / 10, 6)
    gbp.loc["2026-02-04"] = np.nan
    expect.equal(dates_of(s, gbp, "suspect_dates(gbp)"), ["2025-03-12", "2025-03-13"], what="suspect_dates(gbp)")


@check(
    "The threshold is honoured, and the Series given is not changed",
    category="quality",
    concept="ds.robust_summaries",
    feedback="Compare the absolute scores with the `threshold` passed in, and compute the changes into a new "
    "Series rather than writing into the one you were given.",
)
def threshold_and_input(s):
    zar = rates("ZAR")
    before = zar.copy()
    loose = dates_of(s, zar, "suspect_dates(zar, 3.5)", 3.5)
    changes = zar / zar.shift(1) - 1
    scores = (changes - changes.median()) / (1.4826 * (changes - changes.median()).abs().median())
    expected = [day.strftime("%Y-%m-%d") for day in scores.index[scores.abs() > 3.5]]
    expect.equal(loose, expected, what="suspect_dates(zar, 3.5)")
    try:
        s.fn("suspect_dates")(zar)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`suspect_dates(zar)` raised {type(exc).__name__}: {exc}") from None
    expect.true(zar.equals(before), "`suspect_dates` changed the Series it was given.")
