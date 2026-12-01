import math
import sqlite3

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["date", "ticker", "close", "prev_close", "daily_return", "avg_20d"]
TECHNOLOGY = ["ALD", "BWS", "CSM", "HLD", "QLN", "VRC"]
DAYS = 783
_CACHE: dict = {}


def show(value):
    """A value as a learner reading SQL output would expect to see it."""
    return "NULL" if value is None else short(value)


# ---------------------------------------------------------------- the independent reference (pandas)


def reference(s):
    """Every expected value, computed with pandas from the untouched database, never from SQL windows."""
    if "rows" not in _CACHE:
        connection = sqlite3.connect(s.reference_path)
        try:
            prices = pd.read_sql_query(
                "SELECT p.date, p.ticker, p.close FROM prices AS p "
                "JOIN securities AS s ON s.ticker = p.ticker WHERE s.sector = 'Technology'",
                connection,
            )
        finally:
            connection.close()
        prices = prices.sort_values(["ticker", "date"], ignore_index=True)
        closes = prices.groupby("ticker")["close"]
        prices["prev_close"] = closes.shift(1)
        prices["daily_return"] = closes.pct_change(fill_method=None)
        prices["avg_20d"] = closes.transform(lambda series: series.rolling(20).mean())
        # Wrong answers worth recognising, so that a failure can say what happened.
        prices["avg_21"] = closes.transform(lambda series: series.rolling(21).mean())
        prices["avg_partial"] = closes.transform(lambda series: series.rolling(20, min_periods=1).mean())
        prices["avg_running"] = closes.transform(lambda series: series.expanding().mean())
        prices["day_no"] = prices.groupby("ticker").cumcount() + 1

        def native(value):
            return None if pd.isna(value) else float(value)

        rows = []
        for record in prices.to_dict("records"):
            row = {key: native(value) for key, value in record.items() if key not in ("date", "ticker", "day_no")}
            row.update(date=str(record["date"]), ticker=str(record["ticker"]), day_no=int(record["day_no"]))
            rows.append(row)
        _CACHE["rows"] = rows
    return _CACHE["rows"]


def literal_rows(s):
    """The specified result, as plain Python rows, in the specified order."""
    return [tuple(row[name] for name in COLUMNS) for row in reference(s)]


# ---------------------------------------------------------------- reading the player's result


def player_rows(s, *names):
    result = s.result
    if result is None:
        raise CheckFailed("Your SQL did not return any rows to check. The last statement should be a `SELECT`.")
    lowered = [c.lower() for c in result.columns]
    for name in names:
        if name not in lowered:
            raise CheckFailed(
                f"Your result has no column called `{name}`. Its columns are: {', '.join(result.columns)}."
            )
    positions = {name: lowered.index(name) for name in names}
    return [{name: row[positions[name]] for name in names} for row in result.rows]


def keyed(s, name):
    """The player's values of one column, by (ticker, date)."""
    values = {}
    for row in player_rows(s, "date", "ticker", name):
        key = (row["ticker"], row["date"])
        if key in values:
            raise CheckFailed(
                f"{row['ticker']} on {row['date']} appears more than once in your result. Each company should "
                "have exactly one row per day: check the join."
            )
        values[key] = row[name]
    return values


def same(got, want, rel=1e-9):
    if want is None or got is None:
        return got is None and want is None
    if isinstance(got, bool) or not isinstance(got, (int, float)):
        return False
    return math.isclose(got, want, rel_tol=rel, abs_tol=1e-12)


def first_difference(s, name, only=None):
    """The first reference row whose value of `name` the player's result does not match, or None."""
    values = keyed(s, name)
    for row in reference(s):
        if only is not None and not only(row):
            continue
        key = (row["ticker"], row["date"])
        if key not in values:
            raise CheckFailed(
                f"Your result has no row for {row['ticker']} on {row['date']}. Every Technology company should "
                "appear on every day it has a price."
            )
        if not same(values[key], row[name]):
            return row, values[key]
    return None


def mostly(s, name, alternative, only=None):
    """True if the player's column matches an alternative (wrong) calculation on most rows."""
    values = keyed(s, name)
    rows = [row for row in reference(s) if (only is None or only(row)) and row[alternative] is not None]
    hits = sum(1 for row in rows if same(values.get((row["ticker"], row["date"])), row[alternative], rel=1e-7))
    return rows and hits > 0.9 * len(rows)


# ---------------------------------------------------------------- checks


@check(
    "Columns as specified, one row per Technology company per trading day",
    concept="sql.window_frames",
    feedback="A window function adds a column to every row and never removes a row. If rows are missing, "
    "look at the WHERE clause; if there are too many, at the join.",
)
def shape(s):
    rows = player_rows(s, "date", "ticker")
    columns = [c.lower() for c in s.result.columns]
    expect.true(
        columns == COLUMNS,
        f"Your result has the columns ({', '.join(s.result.columns)}); the specification asks for "
        f"({', '.join(COLUMNS)}), in that order.",
    )
    tickers = sorted({row["ticker"] for row in rows})
    expect.equal(tickers, TECHNOLOGY, what="the tickers in your result")
    expect.equal(len(rows), len(TECHNOLOGY) * DAYS, what="the number of rows")
    keyed(s, "close")


@check(
    "prev_close is the same company's close on its previous trading day",
    concept="sql.lag_lead",
    feedback="`LAG(close) OVER (PARTITION BY ticker ORDER BY date)`: the partition keeps each company's "
    "rows together, and the order makes 'previous' mean the previous day.",
)
def previous_close(s):
    difference = first_difference(s, "prev_close", only=lambda row: row["day_no"] > 1)
    if difference is not None:
        row, got = difference
        raise CheckFailed(
            f"On {row['date']} {row['ticker']} has prev_close {show(got)}; its close on the trading day "
            f"before was {show(row['prev_close'])}."
        )


@check(
    "Each company's first day has no previous close and no return",
    category="edge",
    concept="sql.lag_lead",
    feedback="Without `PARTITION BY ticker` the whole result is one partition, and a company's first row "
    "borrows the last close of the company before it. With it, `LAG` returns NULL on each first day, which "
    "is the truth: there is nothing to measure from. A default value such as `LAG(close, 1, close)` would "
    "invent a return of zero.",
)
def first_day(s):
    closes = {row["ticker"]: row["close"] for row in reference(s) if row["day_no"] == DAYS}
    previous = keyed(s, "prev_close")
    returns = keyed(s, "daily_return")
    for index, ticker in enumerate(TECHNOLOGY):
        key = (ticker, "2023-11-01")
        expect.true(key in previous, f"Your result has no row for {ticker} on 2023-11-01, its first day.")
        if previous[key] is not None:
            before = TECHNOLOGY[index - 1] if index else None
            if before and same(previous[key], closes[before]):
                raise CheckFailed(
                    f"{ticker}'s first row has prev_close {show(previous[key])}, which is {before}'s last "
                    f"close: LAG ran on from one company into the next."
                )
            raise CheckFailed(f"{ticker}'s first row, on 2023-11-01, has prev_close {show(previous[key])}; it should be NULL.")
        expect.true(
            returns[key] is None,
            f"{ticker}'s first row, on 2023-11-01, has daily_return {show(returns[key])}; it should be NULL.",
        )


@check(
    "daily_return is close / prev_close - 1, as an unrounded decimal",
    category="numerical",
    concept="fin.simple_return",
    feedback="The firm's returns are decimals: a rise from 40.48 to 40.89 is about 0.0101, never 1.01. "
    "Divide by the previous close, subtract one, and leave the rounding to whoever displays the number.",
)
def daily_return(s):
    values = keyed(s, "daily_return")
    sample = [row for row in reference(s) if row["day_no"] > 1][:200]
    percent = sum(1 for row in sample if same(values.get((row["ticker"], row["date"])), 100 * row["daily_return"], rel=1e-7))
    if percent > 100:
        raise CheckFailed("Your daily_return values are 100 times too large: they are percentages, not decimals.")
    difference = first_difference(s, "daily_return", only=lambda row: row["day_no"] > 1)
    if difference is not None:
        row, got = difference
        raise CheckFailed(
            f"On {row['date']} {row['ticker']} has daily_return {show(got)}; it should be "
            f"{show(row['daily_return'])} ({row['close']} / {row['prev_close']} - 1)."
        )


@check(
    "avg_20d averages exactly the company's last twenty closes",
    category="numerical",
    concept="sql.window_frames",
    feedback="`ROWS BETWEEN 19 PRECEDING AND CURRENT ROW` is twenty rows: nineteen before and today. With "
    "an ORDER BY and no frame written, the frame runs from the first row to today, so the 'average' grows "
    "longer every day.",
)
def twenty_closes(s):
    full = lambda row: row["day_no"] >= 20  # noqa: E731
    difference = first_difference(s, "avg_20d", only=full)
    if difference is None:
        return
    row, got = difference
    if mostly(s, "avg_20d", "avg_running", only=full):
        raise CheckFailed(
            "Your avg_20d is the average of every close up to each day, not of the last twenty: the window "
            "is using its default frame."
        )
    if mostly(s, "avg_20d", "avg_21", only=lambda r: r["day_no"] >= 21):
        raise CheckFailed("Your avg_20d averages twenty-one closes: `20 PRECEDING` plus the current row is one too many.")
    raise CheckFailed(
        f"On {row['date']} {row['ticker']} has avg_20d {show(got)}; the average of its last twenty closes "
        f"is {show(row['avg_20d'])}."
    )


@check(
    "avg_20d is NULL until a company has twenty closes",
    category="edge",
    concept="ds.pandas_rolling",
    feedback="On a company's fifth day a `ROWS BETWEEN 19 PRECEDING` frame holds five rows, and `AVG` "
    "averages those five. pandas' `rolling(20).mean()` gives NaN instead, and so should this column: count "
    "the rows in the same frame with `COUNT(*)` and report the average only when there are twenty.",
)
def null_until_twenty(s):
    values = keyed(s, "avg_20d")
    for row in reference(s):
        got = values.get((row["ticker"], row["date"]))
        if row["day_no"] < 20 and got is not None:
            raise CheckFailed(
                f"{row['ticker']}'s avg_20d on {row['date']}, its day {row['day_no']}, is {show(got)}; with "
                f"only {row['day_no']} close{'s' if row['day_no'] != 1 else ''} so far it should be NULL."
            )
        if row["day_no"] == 20 and got is None:
            raise CheckFailed(
                f"{row['ticker']}'s avg_20d on {row['date']}, its twentieth day, is NULL; twenty closes exist, "
                "so it should be their average."
            )


@check(
    "Rows are sorted by ticker, then date",
    concept="sql.window_frames",
    feedback="The ORDER BY inside OVER orders each window; it does not order the result. Only the "
    "query's own ORDER BY, at the very end, does that.",
)
def sorted_rows(s):
    rows = player_rows(s, "date", "ticker")
    keys = [(row["ticker"], row["date"]) for row in rows]
    for index, (got, want) in enumerate(zip(keys, sorted(keys)), start=1):
        if got != want:
            raise CheckFailed(f"Row {index} is {got[0]} on {got[1]}; in ticker, date order it should be {want[0]} on {want[1]}.")


@check(
    "The whole result agrees with an independent pandas calculation",
    category="numerical",
    concept="ds.pandas_pct_change",
    feedback="These rows were computed in pandas with `shift`, `pct_change(fill_method=None)` and "
    "`rolling(20).mean()`, one company at a time. Two tools that agree, built independently, are the best "
    "evidence that either is right.",
)
def matches_pandas(s):
    s.expect_result(rows=literal_rows(s), columns=COLUMNS, ordered=True)


@check(
    "The query uses window functions",
    category="quality",
    concept="sql.lag_lead",
    feedback="A correlated subquery or a self-join can find the previous close too, but it searches the "
    "table again for every row. A window walks each company's prices once, in order: that is the "
    "technique this ticket is about.",
)
def uses_windows(s):
    expect.true(s.sql_uses("over"), "Your query does not use a window function (`... OVER (...)`).")
