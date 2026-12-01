import copy
import math
import statistics

import pandas as pd

from qcheck import CheckFailed, check, expect

FEED = "lindqvist_sleeve_prices.csv"
WEIGHTS = {"ASE": 0.29, "HLD": 0.16, "HRL": 0.12, "SBT": 0.17, "SLH": 0.26}
FILL = 0.25215890734057894
DROP = 0.3354626380890694
SUSPENDED = [
    "2025-11-13", "2025-11-14", "2025-11-17", "2025-11-18", "2025-11-19", "2025-11-20", "2025-11-21",
    "2025-11-24", "2025-11-25", "2025-11-26", "2025-11-27", "2025-11-28", "2025-12-01", "2025-12-02",
    "2025-12-03",
]
_CACHE = {}


def feed(parse_dates=False):
    key = ("feed", parse_dates)
    if key not in _CACHE:
        _CACHE[key] = pd.read_csv(FEED, parse_dates=["date"] if parse_dates else None)
    return _CACHE[key].copy()


def reference_volatility(rows, weights, method):
    """Plain Python, written independently of pandas: carry or drop, weighted returns, sample std."""
    closes = {(str(pd.Timestamp(d).date()), t): float(c) for d, t, c in zip(rows["date"], rows["ticker"], rows["close"])}
    dates = sorted({d for d, _ in closes})
    if method == "fill":
        table = {}
        for ticker in weights:
            last = None
            for day in dates:
                last = closes.get((day, ticker), last)
                table[(day, ticker)] = last
        used = dates
    else:
        table = closes
        used = [day for day in dates if all((day, ticker) in closes for ticker in weights)]
    sleeve = []
    for before, after in zip(used, used[1:]):
        pairs = [(table.get((before, t)), table.get((after, t))) for t in weights]
        if all(a is not None and b is not None for a, b in pairs):
            sleeve.append(sum(w * (b / a - 1) for w, (a, b) in zip(weights.values(), pairs)))
    return statistics.stdev(sleeve) * math.sqrt(252)


def volatility(s, rows, weights, method, what):
    value = s.call("portfolio_volatility", rows, weights, method)
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise CheckFailed(f"`{what}` should return a single number, but it returned a {type(value).__name__}.") from None
    if math.isnan(number):
        raise CheckFailed(f"`{what}` returned NaN. A missing value has reached the calculation.")
    return number


def without(rows, ticker, days):
    keep = ~((rows["ticker"] == ticker) & rows["date"].astype(str).isin(days))
    return rows[keep].reset_index(drop=True)


@check(
    "The fill method reproduces the lower figure",
    concept="ds.imputation",
    feedback="Carry each share's last close forward with `ffill()`, then take daily returns, weight them, and "
    "take the sample standard deviation times the square root of 252. If your figure is close but not equal, "
    "check that `std` is pandas' (ddof=1) and that no date with a missing return slipped into the sum as a "
    "zero.",
)
def fill_figure(s):
    got = volatility(s, feed(), dict(WEIGHTS), "fill", 'portfolio_volatility(feed, weights, "fill")')
    expect.close(got, FILL, rel=1e-9, what='portfolio_volatility(feed, weights, "fill")')


@check(
    "The drop method reproduces the higher figure",
    concept="ds.missing_data",
    feedback="Drop every date on which any holding has no close (`dropna()` on the wide table) before "
    "computing returns. The return from 12 November to 4 December then appears as a single row, which is "
    "the whole point of the comparison.",
)
def drop_figure(s):
    got = volatility(s, feed(), dict(WEIGHTS), "drop", 'portfolio_volatility(feed, weights, "drop")')
    expect.close(got, DROP, rel=1e-9, what='portfolio_volatility(feed, weights, "drop")')


@check(
    "volatility_gap reports both figures and how far apart they are",
    category="numerical",
    concept="ds.imputation",
    feedback="`relative_difference` is the drop figure divided by the fill figure, minus one: a decimal, "
    "about 0.33 here, not a percentage and not a difference of volatilities.",
)
def gap(s):
    result = s.call("volatility_gap", feed(), dict(WEIGHTS))
    if not isinstance(result, dict):
        raise CheckFailed(f"`volatility_gap(feed, weights)` should return a dict, but it returned a {type(result).__name__}.")
    expect.equal(sorted(result), ["drop", "fill", "relative_difference"], what="sorted(volatility_gap(feed, weights))")
    expect.close(float(result["fill"]), FILL, rel=1e-9, what='volatility_gap(feed, weights)["fill"]')
    expect.close(float(result["drop"]), DROP, rel=1e-9, what='volatility_gap(feed, weights)["drop"]')
    expect.close(float(result["relative_difference"]), DROP / FILL - 1, rel=1e-9, what='volatility_gap(feed, weights)["relative_difference"]')


@check(
    "fill_audit lists the fifteen made-up SBT closes and where each came from",
    concept="ds.imputation",
    feedback="The audit is every cell that is missing in the wide table and present after `ffill()`. "
    "`carried_from` needs the date of the real close: build a table of dates that is missing wherever the "
    "close is missing, forward-fill it in the same way, and read it at the same cells.",
)
def audit(s):
    what = "fill_audit(feed)"
    result = s.call("fill_audit", feed())
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned a {type(result).__name__}.")
    expect.equal(list(result.columns), ["date", "ticker", "close", "carried_from"], what=f"list({what}.columns)")
    expect.equal(len(result), 15, what=f"len({what})")
    expect.true(list(result.index) == list(range(15)), f"`{what}` should have a fresh index 0, 1, 2, ...")
    dates = [str(pd.Timestamp(d).date()) for d in result["date"]]
    expect.equal(dates, SUSPENDED, what=f"the dates in {what}")
    expect.equal(set(result["ticker"]), {"SBT"}, what=f'set({what}["ticker"])')
    expect.true(
        all(abs(float(c) - 77.0) < 1e-9 for c in result["close"]),
        f"Every made-up close should be SBT's last traded close, 77.00 on 12 November; `{what}` has "
        f"{sorted(set(float(c) for c in result['close']))[:3]}.",
    )
    sources = {str(pd.Timestamp(d).date()) for d in result["carried_from"]}
    expect.equal(sources, {"2025-11-12"}, what=f'the dates in {what}["carried_from"]')


@check(
    "The data contracts stop bad weights, and an unknown method is a ValueError",
    category="edge",
    concept="se.assertions",
    feedback="Weights that add up to 0.99 still give a plausible-looking volatility; nothing downstream will "
    "notice. `assert abs(sum(weights.values()) - 1) < 1e-9, \"...\"` stops it. A share in the weights with "
    "no closes in the feed is the same kind of breach. A method name the function does not know is a "
    "caller's mistake: raise ValueError, which `python -O` cannot switch off.",
)
def contracts(s):
    function = s.fn("portfolio_volatility")
    cases = [
        ({**WEIGHTS, "SLH": 0.25}, "weights that add up to 0.99"),
        ({"ASE": 0.29, "HLD": 0.16, "HRL": 0.12, "SBT": 0.17, "XYZ": 0.26}, "a holding, XYZ, with no closes in the feed"),
    ]
    for weights, case in cases:
        try:
            function(feed(), weights, "fill")
        except AssertionError as error:
            expect.true(str(error).strip() != "", f"The assert for {case} has no message. Say what is wrong.")
            continue
        except Exception as error:  # noqa: BLE001
            raise CheckFailed(f"For {case}, `portfolio_volatility` raised {type(error).__name__}: {error}. The contract should fail with an AssertionError.") from None
        raise CheckFailed(f"`portfolio_volatility` produced a figure for {case}. The contract should stop it with an AssertionError.")
    try:
        function(feed(), dict(WEIGHTS), "interpolate")
    except ValueError:
        return
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f'`portfolio_volatility(feed, weights, "interpolate")` raised {type(error).__name__}; it should raise ValueError.') from None
    raise CheckFailed('`portfolio_volatility(feed, weights, "interpolate")` returned a figure; an unknown method should raise ValueError.')


@check(
    "Neither the feed nor the weights are changed",
    category="quality",
    concept="ds.missing_data",
    feedback="Filling or dropping in the feed you were given, or converting its dates in place, changes it for "
    "the next caller, and the second method then runs on the first method's table. Work on copies.",
)
def unchanged(s):
    rows, weights = feed(), dict(WEIGHTS)
    rows_before, weights_before = rows.copy(deep=True), copy.deepcopy(weights)
    try:
        s.fn("volatility_gap")(rows, weights)
        s.fn("fill_audit")(rows)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"Your functions raised {type(error).__name__}: {error}") from None
    expect.true(rows.equals(rows_before) and list(rows.columns) == list(rows_before.columns), "The feed passed in was changed.")
    expect.true(weights == weights_before, "The weights dict passed in was changed.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.imputation",
    feedback="A hidden case lists the weights in a different order from the columns and adds a second, "
    "shorter gap in another share. Weights must be matched to shares by ticker (a Series of weights, or "
    "`returns[list(weights)]`), never by position, and each method must handle gaps in any column.",
)
def other_weights(s):
    rows = without(feed(), "HLD", ["2026-01-14", "2026-01-15", "2026-01-16"])
    weights = {"SLH": 0.10, "SBT": 0.30, "HRL": 0.25, "HLD": 0.20, "ASE": 0.15}
    for method in ["fill", "drop"]:
        got = volatility(s, rows, dict(weights), method, f'portfolio_volatility(feed, weights, "{method}")')
        expect.close(got, reference_volatility(rows, weights, method), rel=1e-9, what=f"the {method} figure for a hidden case")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.missing_data",
    feedback="A hidden case has a share whose first closes are missing. Filling backwards would give it a "
    "price before it had one, which is information from the future. Carry forwards only, and leave the "
    "sleeve without a return until every holding has one.",
)
def late_start(s):
    first_days = sorted(feed()["date"].unique())[:12]
    rows = without(feed(), "HRL", first_days)
    for method in ["fill", "drop"]:
        got = volatility(s, rows, dict(WEIGHTS), method, f'portfolio_volatility(feed, weights, "{method}")')
        expect.close(got, reference_volatility(rows, WEIGHTS, method), rel=1e-9, what=f"the {method} figure for a hidden case")
    audit = s.call("fill_audit", rows)
    expect.equal(len(audit), 15, what="len(fill_audit(feed)) for a hidden case")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.missing_data",
    feedback="A hidden case passes the feed with its rows shuffled and its dates already converted to dates. "
    "Sort by date (pivoting does it for you) and convert the date column whichever form it arrives in, so "
    "that returns run from each day to the next.",
)
def shuffled(s):
    rows = feed(parse_dates=True).sample(frac=1.0, random_state=5).reset_index(drop=True)
    for method, expected in [("fill", FILL), ("drop", DROP)]:
        got = volatility(s, rows, dict(WEIGHTS), method, f'portfolio_volatility(feed, weights, "{method}")')
        expect.close(got, expected, rel=1e-9, what=f"the {method} figure for a hidden case")
