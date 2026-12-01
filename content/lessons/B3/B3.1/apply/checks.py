import numpy as np
import pandas as pd

from qcheck import check, expect, short

PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
FOUNDATION = ["FLM", "CFA", "QWL", "GWC", "LWO"]

# An independent reference: a dict of numpy return arrays per ticker, each sorted by date.
_by_ticker = {t: g.sort_values("date") for t, g in PRICES.groupby("ticker")}
DATES = np.sort(PRICES["date"].unique())[1:]


def reference_bad(ticker, threshold):
    g = _by_ticker[ticker]
    closes = g["close"].to_numpy()
    r = closes[1:] / closes[:-1] - 1
    return set(pd.to_datetime(g["date"].to_numpy()[1:][r <= threshold]))


def as_dates(result, what):
    expect.true(isinstance(result, set), f"`{what}` should return a set of dates, but it returned {short(result)}.")
    return {pd.Timestamp(d) for d in result}


# A small table, rows shuffled, two tickers interleaved, with returns of exactly -0.25 (75/100 and 30/40).
TOY = pd.DataFrame({
    "date": pd.to_datetime(["2026-01-07", "2026-01-05", "2026-01-08", "2026-01-06",
                            "2026-01-06", "2026-01-08", "2026-01-05", "2026-01-07"]),
    "ticker": ["BBB", "AAA", "AAA", "AAA", "BBB", "BBB", "BBB", "AAA"],
    "close": [30.0, 100.0, 60.0, 75.0, 40.0, 33.0, 40.0, 75.0],
    "volume": [10, 10, 10, 10, 10, 10, 10, 10],
})


@check("The sample space is the 782 days that have a return", concept="prob.sample_space",
       feedback="Every event must sit inside the sample space, and the earliest date cannot be a bad day because it "
       "has no previous close. The sample space is every other date in the table.")
def space(s):
    days = as_dates(s.call("day_space", PRICES), "day_space(prices)")
    expect.true(len(days) == 782, f"`day_space(prices)` should hold 782 dates, but it holds {len(days)}.")
    expect.true(PRICES["date"].min() not in days, "`day_space(prices)` contains the earliest date, which has no return.")
    expect.true(days == set(pd.to_datetime(DATES)), "`day_space(prices)` should be every date in the table except the earliest.")


@check("CFA's bad days at -2%: the right 68 dates", concept="prob.sample_space",
       feedback="A bad day is a date whose simple return, the close over the previous close minus one, is at or "
       "below the threshold. Compute it within the ticker, in date order.")
def cfa(s):
    got = as_dates(s.call("bad_days", PRICES, "CFA", -0.02), 'bad_days(prices, "CFA", -0.02)')
    want = reference_bad("CFA", -0.02)
    expect.true(got == want, f'`bad_days(prices, "CFA", -0.02)` should hold {len(want)} dates, but it holds {len(got)}'
                + (f"; for example it has {min(got - want).date()} which it should not." if got - want else ".")
                + (f" It misses {min(want - got).date()}." if want - got else ""))


@check("Returns are computed within each ticker in date order, and the threshold itself counts", category="edge",
       concept="py.sets",
       feedback="The rows of `prices` are not sorted, and tickers are interleaved. Put each ticker's closes in date "
       "order before computing returns, and use 'at or below' (`<=`) for a bad day.")
def shuffled(s):
    got = as_dates(s.call("bad_days", TOY, "AAA", -0.25), 'bad_days(toy, "AAA", -0.25)')
    expect.true(got == {pd.Timestamp("2026-01-06")},
                f'In a small shuffled table, AAA falls from 100 to 75 (exactly -0.25) on 6 January, so `bad_days(toy, '
                f'"AAA", -0.25)` should be that one date. It gave {sorted(d.date().isoformat() for d in got)}.')
    got = as_dates(s.call("bad_days", TOY, "BBB", -0.25), 'bad_days(toy, "BBB", -0.25)')
    expect.true(got == {pd.Timestamp("2026-01-07")},
                f'In the same table BBB falls from 40 to 30 on 7 January, so `bad_days(toy, "BBB", -0.25)` should be '
                f"that one date. It gave {sorted(d.date().isoformat() for d in got)}.")


@check("At least one of the five had a bad day on 187 of 782 days", concept="prob.complement_union",
       feedback="\"At least one\" is the union of the five sets of bad days. Count the union, not the sum of the five "
       "counts, which counts a day with two bad holdings twice, and divide by the size of the sample space (the days "
       "with a return), not by the number of dates in the file.")
def foundation(s):
    union = set().union(*(reference_bad(t, -0.02) for t in FOUNDATION))
    expect.close(s.call("share_at_least_one", PRICES, FOUNDATION, -0.02), len(union) / len(DATES), kind="closed_form",
                 what="share_at_least_one(prices, FOUNDATION, -0.02)")


@check("Two holdings obey inclusion-exclusion", concept="prob.complement_union",
       feedback="For two events, P(A or B) = P(A) + P(B) - P(A and B). The share for two tickers must match that "
       "rule applied to their own bad days.")
def two(s):
    a, b = reference_bad("CFA", -0.02), reference_bad("FLM", -0.02)
    n = len(DATES)
    expected = len(a) / n + len(b) / n - len(a & b) / n
    expect.close(s.call("share_at_least_one", PRICES, ["CFA", "FLM"], -0.02), expected, kind="closed_form",
                 what='share_at_least_one(prices, ["CFA", "FLM"], -0.02)')


@check("union_report: observed share, bounds and the unconnected figure", concept="prob.complement_union",
       feedback="Each ticker's share is its number of bad days over the size of the sample space. The bounds are the "
       "largest share and the sum capped at 1; the unconnected figure is one minus the product of (1 - share).")
def report(s):
    got = s.call("union_report", PRICES, FOUNDATION, -0.02)
    what = "union_report(prices, FOUNDATION, -0.02)"
    expect.true(isinstance(got, dict) and set(got) == {"observed", "lower", "upper", "unconnected"},
                f"`{what}` should be a dict with the keys 'observed', 'lower', 'upper' and 'unconnected', but it is {short(got)}.")
    n = len(DATES)
    shares = np.array([len(reference_bad(t, -0.02)) / n for t in FOUNDATION])
    union = set().union(*(reference_bad(t, -0.02) for t in FOUNDATION))
    expect.close(got["observed"], len(union) / n, kind="closed_form", what=f'{what}["observed"]')
    expect.close(got["lower"], float(shares.max()), kind="closed_form", what=f'{what}["lower"]')
    expect.close(got["upper"], float(min(1.0, shares.sum())), kind="closed_form", what=f'{what}["upper"]')
    expect.close(got["unconnected"], float(1 - np.prod(1 - shares)), kind="closed_form", what=f'{what}["unconnected"]')


@check("The observed share always lies between the bounds", category="numerical", concept="prob.complement_union",
       feedback="Any data at all must respect the axioms, so an observed union can never fall outside the bounds. "
       "If yours does, the shares and the union are being measured on different sample spaces.")
def between(s):
    for threshold, tickers in [(-0.01, FOUNDATION), (-0.03, FOUNDATION), (-0.02, ["CFA", "GWC"])]:
        got = s.call("union_report", PRICES, tickers, threshold)
        expect.true(got["lower"] - 1e-12 <= got["observed"] <= got["upper"] + 1e-12,
                    f"`union_report(prices, {tickers}, {threshold})` has observed {got['observed']:.4f} outside "
                    f"({got['lower']:.4f}, {got['upper']:.4f}).")


@check("With a single ticker the four figures coincide", category="edge", concept="prob.sample_space",
       feedback="With one event there is nothing to overlap: the union, both bounds and the unconnected figure are "
       "all that event's own share.")
def single(s):
    got = s.call("union_report", PRICES, ["GWC"], -0.02)
    share = len(reference_bad("GWC", -0.02)) / len(DATES)
    for key in ("observed", "lower", "upper", "unconnected"):
        expect.close(got[key], share, kind="closed_form", what=f'union_report(prices, ["GWC"], -0.02)["{key}"]')


@check("prices is not modified", category="quality", concept="py.sets",
       feedback="Work on a pivoted or sorted copy. Sorting or adding a column in place changes the caller's table.")
def unchanged(s):
    s.expect_no_mutation("share_at_least_one", PRICES.copy(), ["CFA", "FLM"], -0.02)
    s.expect_no_mutation("union_report", TOY.copy(), ["AAA", "BBB"], -0.25)
