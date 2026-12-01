import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

COLUMNS = ["date", "ticker", "verdict", "move", "reason"]
NO_ACTIONS = pd.DataFrame(
    {"ticker": pd.Series([], dtype="object"), "effective_date": pd.to_datetime([]), "ratio": pd.Series([], dtype="float64")}
)

# What the manifest of the vendor's feed says is wrong with it, and nothing else.
FEED_FINDINGS = [
    ("2025-12-11", "SBT", "error", 677.90 / 65.53 - 1),
    ("2026-03-18", "AMM", "error", 1817.30 / 184.82 - 1),
    ("2026-05-18", "NGB", "split", 218.20 / 437.14 - 1),
    ("2026-06-26", "HVU", "stale", 0.0),
    ("2026-10-08", "PNF", "error", 4.38 / 44.01 - 1),
]
STALE_REPEATS = ["2026-06-26", "2026-06-29", "2026-06-30", "2026-07-01", "2026-07-02"]


def load_feed():
    return pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])


def load_actions():
    return pd.read_csv("corporate_actions.csv", parse_dates=["effective_date"])


def load_november():
    return pd.read_csv("vendor_feed_2026-11.csv", parse_dates=["date"])


def review(s, prices, actions, what):
    """Call review_feed and check the shape of what comes back."""
    result = s.call("review_feed", prices, actions)
    expect.true(
        isinstance(result, pd.DataFrame),
        f"`{what}` should return a DataFrame, but it returned {short(result)} ({type(result).__name__}).",
    )
    expect.equal(list(result.columns), COLUMNS, what=f"list({what}.columns)")
    return result


def verdicts(result):
    try:
        days = pd.to_datetime(result["date"]).dt.strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        raise CheckFailed("The `date` column should hold dates, as in the feed.") from None
    return list(zip(days, result["ticker"], result["verdict"]))


def repair(s, prices, actions, what):
    result = s.call("repair_feed", prices, actions)
    expect.true(
        isinstance(result, pd.DataFrame),
        f"`{what}` should return a DataFrame, but it returned {short(result)} ({type(result).__name__}).",
    )
    expect.equal(list(result.columns), list(prices.columns), what=f"list({what}.columns)")
    expect.true(
        len(result) == len(prices) and result.index.equals(prices.index),
        f"`{what}` should keep every row of the feed, in the same order and with the same index. It returned "
        f"{len(result)} rows for {len(prices)}.",
    )
    expect.true(
        result["close"].dtype == "float64" and result["volume"].dtype == "int64",
        f"In `{what}`, `close` should stay float64 and `volume` int64, but they are {result['close'].dtype} and "
        f"{result['volume'].dtype}.",
    )
    return result


def plain(value):
    """NumPy scalars as Python ones, so that messages read 176708 rather than np.int64(176708)."""
    return value.item() if hasattr(value, "item") else value


def expect_same_feed(actual, expected, what):
    """Row-by-row comparison that names the first row that differs."""
    for column in ["date", "ticker", "volume"]:
        differs = actual[column].to_numpy() != expected[column].to_numpy()
        if differs.any():
            row = expected[differs].iloc[0]
            got = actual[differs].iloc[0][column]
            raise CheckFailed(
                f"In `{what}`, the {column} of {row['ticker']} on {row['date']:%Y-%m-%d} should be "
                f"{plain(row[column])!r}, but it is {plain(got)!r}."
            )
    got, want = actual["close"].to_numpy(dtype="float64"), expected["close"].to_numpy(dtype="float64")
    for position in range(len(want)):
        a, e = got[position], want[position]
        if np.isnan(a) and np.isnan(e):
            continue
        if np.isnan(a) or np.isnan(e) or abs(a - e) > 1e-9:
            row = expected.iloc[position]
            should = "missing" if np.isnan(e) else repr(float(e))
            raise CheckFailed(
                f"In `{what}`, the close of {row['ticker']} on {row['date']:%Y-%m-%d} should be {should}, "
                f"but it is {'missing' if np.isnan(a) else repr(float(a))}."
            )


def expected_repair_of_feed(feed):
    expected = feed.copy()
    for day, ticker, verdict, _ in FEED_FINDINGS:
        if verdict == "error":
            expected.loc[(expected["ticker"] == ticker) & (expected["date"] == day), "close"] = np.nan
    expected.loc[(expected["ticker"] == "HVU") & expected["date"].isin(pd.to_datetime(STALE_REPEATS)), "close"] = np.nan
    before = (expected["ticker"] == "NGB") & (expected["date"] < "2026-05-18")
    expected.loc[before, "close"] = expected.loc[before, "close"] / 2
    expected.loc[before, "volume"] = expected.loc[before, "volume"] * 2
    return expected


# ---- hidden deliveries, built from moves so that every verdict is known by construction --------------

QUIET = [0.004, -0.003, 0.002, -0.005, 0.003, -0.002, 0.005, -0.004, 0.001, -0.001, 0.003, -0.002]


def share(ticker, price, moves, volume=50_000, start="2027-01-04"):
    closes = [price]
    for move in moves:
        closes.append(round(closes[-1] * (1 + move), 2))
    return pd.DataFrame(
        {
            "date": pd.bdate_range(start, periods=len(closes)),
            "ticker": ticker,
            "close": np.array(closes, dtype="float64"),
            "volume": np.full(len(closes), volume, dtype="int64"),
        }
    )


def day(position, start="2027-01-04"):
    return pd.bdate_range(start, periods=position + 1)[-1]


def delivery_a():
    """Real moves the rules must keep, and an error nothing yet confirms."""
    quiet = QUIET * 2
    quiet[14] = -0.09                                   # a quiet share's genuine fall: flagged by its score
    volatile = [m * 15 for m in QUIET * 2]
    volatile[9] = 0.27                                  # a volatile share's genuine jump: flagged by its size
    last_row = share("KMP", 80.0, QUIET)
    last_row.loc[last_row.index[-1], "close"] = round(last_row["close"].iloc[-2] * 100, 2)
    prices = pd.concat(
        [share("HLD", 120.0, quiet), share("LDR", 40.0, volatile), last_row, share("ELB", 64.0, QUIET * 2)],
        ignore_index=True,
    )
    actions = pd.DataFrame(
        {"ticker": ["ELB"], "effective_date": pd.to_datetime(["2027-01-11"]), "ratio": [2.0]}
    )
    expected = [
        (day(10).strftime("%Y-%m-%d"), "LDR", "event"),
        (day(12).strftime("%Y-%m-%d"), "KMP", "event"),
        (day(15).strftime("%Y-%m-%d"), "HLD", "event"),
    ]
    return prices, actions, sorted(expected)


def delivery_b():
    """Errors and splits in other shapes, delivered out of order."""
    bad = share("MDO", 150.0, QUIET * 2)
    bad.loc[8, "close"] = round(bad.loc[8, "close"] / 100, 2)    # decimal point two places to the left
    bad.loc[9, "close"] = np.nan                                  # and no close at all the next day
    three = QUIET * 2
    three[11] = (1 / 3) * 1.01 - 1                                # 3-for-1 split, the share up 1% that day
    three_for_two = QUIET * 2
    three_for_two[5] = (1 / 1.5) * 0.995 - 1                      # 3-for-2 split, the share down 0.5%
    frozen = share("BRE", 210.0, QUIET * 2)
    frozen.loc[5:6, "close"] = frozen.loc[4, "close"]            # three identical closes: positions 4 to 6
    frozen.loc[13:16, "close"] = frozen.loc[12, "close"]         # five identical closes: positions 12 to 16
    prices = pd.concat(
        [bad, share("FNM", 90.0, three, volume=31_000), share("CPM", 60.0, three_for_two, volume=12_346), frozen],
        ignore_index=True,
    )
    prices = prices.sample(frac=1, random_state=7)
    actions = pd.DataFrame(
        {
            "ticker": ["FNM", "CPM", "MDO"],
            "effective_date": pd.to_datetime([day(12), day(6), "2027-03-01"]),
            "ratio": [3.0, 1.5, 2.0],
        }
    )
    expected_review = sorted(
        [
            (day(8).strftime("%Y-%m-%d"), "MDO", "error"),
            (day(12).strftime("%Y-%m-%d"), "FNM", "split"),
            (day(6).strftime("%Y-%m-%d"), "CPM", "split"),
            (day(13).strftime("%Y-%m-%d"), "BRE", "stale"),
        ]
    )
    expected = prices.copy()
    expected.loc[(expected["ticker"] == "MDO") & (expected["date"] == day(8)), "close"] = np.nan
    expected.loc[(expected["ticker"] == "BRE") & expected["date"].isin([day(p) for p in range(13, 17)]), "close"] = np.nan
    for ticker, position, ratio in [("FNM", 12, 3.0), ("CPM", 6, 1.5)]:
        earlier = (expected["ticker"] == ticker) & (expected["date"] < day(position))
        expected.loc[earlier, "close"] = expected.loc[earlier, "close"] / ratio
        expected.loc[earlier, "volume"] = (expected.loc[earlier, "volume"] * ratio).round().astype("int64")
    return prices, actions, expected_review, expected


# ---- checks ---------------------------------------------------------------------------------------------


@check(
    "review_feed on the feed: three keying errors, Northgate's split and Highveld's stale run, each once",
    concept="ds.outlier_rules",
    feedback="Measure each share against its own robust yardstick: 1.4826 x the median absolute deviation of "
    "its moves. The stormy December produced genuine moves of up to about 9 robust standard deviations, which "
    "the limit of 10 leaves alone. A keying error produces two flagged moves, into the bad price and out of it; "
    "report the error once, on the bad price's own date. Highveld's six identical closes are a stale run, "
    "reported on the first close that repeats the one before.",
)
def feed_verdicts(s):
    result = review(s, load_feed(), load_actions(), "review_feed(feed, actions)")
    expect.equal(
        verdicts(result),
        [(d, t, v) for d, t, v, _ in FEED_FINDINGS],
        what="the (date, ticker, verdict) rows of review_feed(feed, actions)",
    )


@check(
    "Each finding carries its move and a reason a person can check, sorted by date and indexed from 0",
    category="quality",
    concept="ds.outlier_rules",
    feedback="`move` is the move into the reported close as a decimal (+9.34 for SBT's 677.90, 0.0 for a stale "
    "run). `reason` is a sentence with the numbers that decided the verdict: the closes either side, the ratio, "
    "the length of the run. Sort by date and ticker and `reset_index(drop=True)`.",
)
def feed_details(s):
    result = review(s, load_feed(), load_actions(), "review_feed(feed, actions)")
    expect.true(
        list(result.index) == list(range(len(result))),
        "`review_feed(feed, actions)` should be indexed 0, 1, 2, ... Use `reset_index(drop=True)` after sorting.",
    )
    expect.equal(len(result), len(FEED_FINDINGS), what="len(review_feed(feed, actions))")
    for (day_, ticker, _, move), got, reason in zip(FEED_FINDINGS, result["move"], result["reason"]):
        expect.close(got, move, tol=1e-6, what=f"the move of {ticker} on {day_}")
        expect.true(
            isinstance(reason, str) and len(reason.split()) >= 4 and any(ch.isdigit() for ch in reason),
            f"The reason for {ticker} on {day_} is {reason!r}. It should be a sentence with the numbers that "
            "decided the verdict.",
        )


@check(
    "November: Quillon's 10,450 is an error and Crestfall's profit warning is an event",
    concept="ds.outlier_rules",
    feedback="Both moves are far beyond every limit; the verdict comes from the next close. Quillon's next close, "
    "103.95, is back within 1% of 104.50 and nowhere near 10,450. Crestfall's next close, 6.21, stays 40% below "
    "10.41. A move the next close does not take back is the market's.",
)
def november_verdicts(s):
    result = review(s, load_november(), load_actions(), "review_feed(november, actions)")
    expect.equal(
        verdicts(result),
        [("2026-11-17", "QLN", "error"), ("2026-11-19", "CFA", "event")],
        what="the (date, ticker, verdict) rows of review_feed(november, actions)",
    )
    expect.close(result["move"].iloc[0], 99.0, tol=1e-6, what="the move of QLN on 2026-11-17")
    expect.close(result["move"].iloc[1], 6.45 / 10.41 - 1, tol=1e-6, what="the move of CFA on 2026-11-19")


@check(
    "Without the corporate actions calendar, Northgate's halving is an event, not a split and not an error",
    category="edge",
    concept="ds.outlier_rules",
    feedback="A price that halves and stays halved looks exactly like a crash. Only the calendar can say it was a "
    "split, so with no calendar the move cannot be shown to be wrong, and an unexplained move is an event. Never "
    "infer a split from the size of the move alone. An empty `actions` table must work too.",
)
def without_calendar(s):
    result = review(s, load_feed(), NO_ACTIONS, "review_feed(feed, no_actions)")
    expected = [(d, t, "event" if v == "split" else v) for d, t, v, _ in FEED_FINDINGS]
    expect.equal(verdicts(result), expected, what="the (date, ticker, verdict) rows of review_feed(feed, no_actions)")


@check(
    "repair_feed on the feed: errors and stale repeats blanked, Northgate restated in post-split shares",
    concept="ds.missing_data",
    feedback="An error's close becomes missing: we do not know the true value and must not guess it. Highveld's "
    "first close of 337.07 was real; the five repeats become missing. Every Northgate close before 2026-05-18 is "
    "divided by 2 and every volume before it multiplied by 2. Every other row is exactly as delivered, including "
    "the closes the vendor never sent.",
)
def feed_repaired(s):
    feed = load_feed()
    result = repair(s, feed, load_actions(), "repair_feed(feed, actions)")
    expect_same_feed(result, expected_repair_of_feed(feed), "repair_feed(feed, actions)")


@check(
    "repair_feed on November: Quillon's bad price blanked, Crestfall's fall left exactly as it happened",
    concept="ds.winsorisation",
    feedback="An event is not repaired, clipped, winsorised or smoothed. Crestfall's 6.45 is what the Brandt "
    "Family Trust's shares were worth that evening, and the report must show the loss. Only a close shown to be "
    "wrong may change.",
)
def november_repaired(s):
    november = load_november()
    result = repair(s, november, load_actions(), "repair_feed(november, actions)")
    expected = november.copy()
    expected.loc[(expected["ticker"] == "QLN") & (expected["date"] == "2026-11-17"), "close"] = np.nan
    expect_same_feed(result, expected, "repair_feed(november, actions)")


@check(
    "The repaired feed passes the desk's sanity checks: a second review finds nothing left to repair",
    category="numerical",
    concept="se.assertions",
    feedback="After a correct repair, every close is positive or missing, and reviewing the repaired feed with "
    "the same calendar finds no error, no split and no stale run: the split has disappeared from the history, "
    "the bad prices and the repeats are gone. If something is found, the repair left part of a problem behind.",
)
def second_review(s):
    feed = load_feed()
    actions = load_actions()
    repaired = repair(s, feed, actions, "repair_feed(feed, actions)")
    closes = repaired["close"].dropna()
    expect.true(bool((closes > 0).all()), "The repaired feed contains a close at or below zero.")
    again = review(s, repaired, actions, "review_feed(repaired, actions)")
    expect.equal(verdicts(again), [], what="the findings of review_feed(repair_feed(feed, actions), actions)")


@check(
    "Neither function changes the DataFrames it is given",
    category="quality",
    concept="ds.missing_data",
    feedback="The feed is evidence, and the calendar is somebody else's table. Start the repair from "
    "`prices.copy()` and sort or filter into new variables: `sort_values` and `dropna` without `inplace` "
    "return new tables, and assigning into `prices` changes the caller's.",
)
def untouched(s):
    for name in ["review_feed", "repair_feed"]:
        feed, actions = load_feed(), load_actions()
        feed_before, actions_before = feed.copy(), actions.copy()
        try:
            s.fn(name)(feed, actions)
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(f"`{name}(feed, actions)` raised {type(exc).__name__}: {exc}") from None
        expect.true(feed.equals(feed_before), f"`{name}` changed the feed it was given.")
        expect.true(actions.equals(actions_before), f"`{name}` changed the corporate actions table it was given.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.robust_summaries",
    feedback="A hidden delivery holds moves that must be left alone: a real fall in a very quiet share, flagged "
    "by its robust score although it is under 25%; a real jump in a very volatile share, flagged by its size "
    "although its score is ordinary; a bad-looking price on the last row, with no next close to confirm it; "
    "and a split in the calendar that the vendor has already applied, so the feed shows no move. Each flagged "
    "move is an event, and the repair changes nothing at all.",
)
def moves_to_keep(s):
    prices, actions, expected = delivery_a()
    result = review(s, prices, actions, "review_feed(...)")
    expect.equal(verdicts(result), expected, what="the findings")
    expect_same_feed(repair(s, prices, actions, "repair_feed(...)"), prices, "repair_feed(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.outlier_rules",
    feedback="A hidden delivery arrives out of date order and holds: a price with its decimal point two places "
    "to the left, followed by a day with no close, so the confirming close is the next available one; a 3-for-1 "
    "and a 3-for-2 split, whose volumes must be multiplied by the ratio and rounded to whole shares; and two runs "
    "of identical closes, one of three (not stale) and one of five. The repair keeps the delivery's own row "
    "order and index.",
)
def other_shapes(s):
    prices, actions, expected_review, expected_repair = delivery_b()
    result = review(s, prices, actions, "review_feed(...)")
    expect.equal(verdicts(result), expected_review, what="the findings")
    repaired = repair(s, prices, actions, "repair_feed(...)")
    expect_same_feed(repaired, expected_repair, "repair_feed(...)")
