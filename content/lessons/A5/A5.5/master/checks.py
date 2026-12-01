import math
import sqlite3

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = [
    "sector", "ticker", "peak_date", "peak_close", "trough_date", "trough_close",
    "max_drawdown", "days_to_trough", "recovery_date", "sector_rank",
]
_CACHE: dict = {}


def show(value):
    """A value as a learner reading SQL output would expect to see it."""
    return "NULL" if value is None else short(value)


# ---------------------------------------------------------------- the independent reference (pandas)


def load_prices(connection):
    return pd.read_sql_query(
        "SELECT p.date, p.ticker, p.close, s.sector FROM prices AS p JOIN securities AS s ON s.ticker = p.ticker",
        connection,
    )


def drawdown_table(prices):
    """Naledi's table computed with pandas and plain loops: cummax, then one company at a time."""
    records = []
    for ticker, group in prices.sort_values(["ticker", "date"]).groupby("ticker", sort=True):
        group = group.reset_index(drop=True)
        closes = group["close"].astype(float)
        high = closes.cummax()
        depth = closes / high - 1
        trough = int(depth.idxmin())  # idxmin returns the first of equal minima
        peak_close = float(high[trough])
        peak = max(i for i in range(trough + 1) if closes[i] == peak_close)
        later = [i for i in range(trough + 1, len(closes)) if closes[i] >= peak_close]
        records.append({
            "sector": str(group["sector"][0]),
            "ticker": str(ticker),
            "peak_date": str(group["date"][peak]),
            "peak_close": peak_close,
            "trough_date": str(group["date"][trough]),
            "trough_close": float(closes[trough]),
            "max_drawdown": float(closes[trough] / peak_close - 1),
            "days_to_trough": trough - peak,
            "recovery_date": str(group["date"][later[0]]) if later else None,
            "lowest_close": float(closes.min()),
        })
    table = pd.DataFrame(records)
    table["sector_rank"] = table.groupby("sector")["max_drawdown"].rank(method="min").astype(int)
    table = table.sort_values(["sector", "sector_rank", "ticker"], ignore_index=True)
    rows = []
    for record in table.to_dict("records"):
        record["sector_rank"] = int(record["sector_rank"])
        record["days_to_trough"] = int(record["days_to_trough"])
        rows.append(record)
    return rows


def reference(s):
    if "rows" not in _CACHE:
        connection = sqlite3.connect(s.reference_path)
        try:
            _CACHE["rows"] = drawdown_table(load_prices(connection))
        finally:
            connection.close()
    return _CACHE["rows"]


# ---------------------------------------------------------------- reading the player's result


class Result:
    def __init__(self, columns, rows):
        self.columns, self.rows = columns, rows


def player_rows(s, *names, result=None):
    result = result if result is not None else s.result
    if result is None:
        raise CheckFailed("Your SQL did not return any rows to check. The last statement should be a `SELECT`.")
    lowered = [c.lower() for c in result.columns]
    for name in names:
        if name not in lowered:
            raise CheckFailed(f"Your result has no column called `{name}`. Its columns are: {', '.join(result.columns)}.")
    positions = {name: lowered.index(name) for name in names}
    return [{name: row[positions[name]] for name in names} for row in result.rows]


def by_ticker(s, *names, result=None):
    rows = {}
    for row in player_rows(s, "ticker", *names, result=result):
        if row["ticker"] in rows:
            raise CheckFailed(f"{row['ticker']} appears more than once in your result; the table has one row per company.")
        rows[row["ticker"]] = row
    return rows


def same(got, want, rel=1e-9):
    if want is None or got is None:
        return got is None and want is None
    if isinstance(want, str):
        return got == want
    if isinstance(got, bool) or not isinstance(got, (int, float)):
        return False
    return math.isclose(got, want, rel_tol=rel, abs_tol=1e-12)


def compare(s, names, expected, result=None, label=""):
    mine = by_ticker(s, *names, result=result)
    for want in expected:
        got = mine.get(want["ticker"])
        if got is None:
            raise CheckFailed(f"Your result has no row for {want['ticker']}{label}.")
        for name in names:
            if not same(got[name], want[name]):
                raise CheckFailed(f"{want['ticker']}{label} has {name} {show(got[name])}; it should be {show(want[name])}.")


def run_on_copy(s, prepare):
    """Run the player's statements on a private copy of the untouched database, changed by `prepare`."""
    source = sqlite3.connect(s.reference_path)
    copy = sqlite3.connect(":memory:", isolation_level=None)
    try:
        source.backup(copy)
    finally:
        source.close()
    try:
        prepare(copy)
        result = None
        for statement in s.statements:
            cursor = copy.execute(statement)
            if cursor.description is not None:
                result = Result([d[0] for d in cursor.description], [tuple(r) for r in cursor.fetchall()])
        prices = load_prices(copy)
    except sqlite3.Error as error:
        raise CheckFailed(f"Your query failed on a changed copy of the database: {error}") from None
    finally:
        copy.close()
    if result is None:
        raise CheckFailed("Your SQL did not return any rows to check. The last statement should be a `SELECT`.")
    return result, prices


def path(anchors):
    """Closes joined by straight lines between (day, close) anchors, in whole cents."""
    closes = []
    for (start, low), (end, high) in zip(anchors, anchors[1:]):
        for day in range(start, end):
            closes.append(round(low + (high - low) * (day - start) / (end - start), 2))
    closes.append(anchors[-1][1])
    return closes


def deeper_later(n):
    """Falls 50% from 100 to its lowest close, 50; later climbs to 300 and falls 60% to 120."""
    return path([(0, 60.0), (50, 100.0), (100, 50.0), (300, 300.0), (400, 120.0), (n - 1, 200.0)])


def plateau(n):
    """Closes at 20 on day 40, dips, closes at exactly 20 again on day 42, falls 40% to day 120, creeps back
    to 19.99 on day 200, closes at exactly 20 on day 201, and keeps rising."""
    closes = path([(0, 10.0), (40, 20.0)])[:40]
    closes += [20.0, 19.5, 20.0]
    closes += path([(42, 20.0), (120, 12.0), (200, 19.99)])[1:]
    closes += [20.0]
    closes += path([(201, 20.0), (n - 1, 30.0)])[1:]
    return closes


def hidden(s):
    """The player's table on a copy of the database in which three companies' prices were replaced."""
    if "hidden" not in _CACHE:
        def prepare(connection):
            dates = [row[0] for row in connection.execute("SELECT DISTINCT date FROM prices ORDER BY date")]
            for ticker, closes in (("KMP", deeper_later(len(dates))), ("GWC", plateau(len(dates)))):
                assert len(closes) == len(dates), "a constructed price path must cover every date"
                connection.executemany(
                    "UPDATE prices SET close = ? WHERE ticker = ? AND date = ?",
                    [(close, ticker, day) for day, close in zip(dates, closes)],
                )
            # ARDM's closes become BMH's, so the two fall together.
            connection.execute(
                "UPDATE prices SET close = (SELECT b.close FROM prices AS b WHERE b.ticker = 'BMH' AND b.date = prices.date) "
                "WHERE ticker = 'ARDM'"
            )

        result, prices = run_on_copy(s, prepare)
        _CACHE["hidden"] = (result, drawdown_table(prices))
    return _CACHE["hidden"]


# ---------------------------------------------------------------- checks


@check(
    "One row per company, with Naledi's ten columns in her order",
    concept="sql.window_ranking",
    feedback="Reduce each company to its single worst day before building the row: a `ROW_NUMBER()` per "
    "company, kept where it is 1, does that.",
)
def shape(s):
    player_rows(s)
    expect.true(
        [c.lower() for c in s.result.columns] == COLUMNS,
        f"Your result has the columns ({', '.join(s.result.columns)}); the specification asks for "
        f"({', '.join(COLUMNS)}), in that order.",
    )
    mine = by_ticker(s)
    expect.equal(len(mine), 60, what="the number of companies in your result")


@check(
    "The depth of each company's worst fall, its high and its low",
    category="numerical",
    concept="fin.drawdown",
    feedback="The drawdown is measured from the running high: `MAX(close)` over every day up to and "
    "including the current one. The worst fall is the most negative close / running high - 1, which is "
    "not always the fall to the lowest price.",
)
def depth(s):
    mine = by_ticker(s, "trough_close", "max_drawdown")
    for want in reference(s):
        got = mine.get(want["ticker"])
        if got is not None and not same(got["max_drawdown"], want["max_drawdown"]) and same(got["trough_close"], want["lowest_close"]):
            raise CheckFailed(
                f"{want['ticker']}'s trough is its lowest close, {want['lowest_close']}, but its deepest fall was to "
                f"{want['trough_close']} from a higher peak: a max_drawdown of {want['max_drawdown']:.4f}."
            )
    compare(s, ["max_drawdown", "peak_close", "trough_close"], reference(s))


@check(
    "The dates of each peak and trough",
    concept="sql.window_frames",
    feedback="The trough is the first day at the deepest drawdown: order the candidates by drawdown and then "
    "by date. The peak is the last day on or before the trough on which the close equalled the running "
    "high, which a running `MAX(CASE WHEN close = running_high THEN ... END)` can carry forward.",
)
def dates(s):
    compare(s, ["trough_date", "peak_date"], reference(s))


@check(
    "days_to_trough counts trading days from peak to trough",
    category="numerical",
    concept="sql.window_ranking",
    feedback="Calendar days include weekends. Number each company's trading days with `ROW_NUMBER()` and "
    "subtract the peak's number from the trough's.",
)
def days(s):
    compare(s, ["days_to_trough"], reference(s))


@check(
    "recovery_date is the first later close at or above the peak, or NULL",
    category="edge",
    concept="fin.drawdown",
    feedback="Search only the days after the trough, and compare with the peak close using `>=`. A company "
    "still below its old high on the last day has no recovery date: NULL, not the last date and not the "
    "peak date.",
)
def recovery(s):
    compare(s, ["recovery_date"], reference(s))


@check(
    "sector_rank puts the deepest fall in each sector first",
    concept="sql.window_ranking",
    feedback="`RANK()` partitioned by sector and ordered by `max_drawdown` ascending: the most negative "
    "drawdown is the deepest.",
)
def ranks(s):
    compare(s, ["sector", "sector_rank"], reference(s))


@check(
    "The whole table, in the specified order, agrees with an independent pandas calculation",
    category="numerical",
    concept="fin.drawdown",
    feedback="These rows were built with pandas' `cummax()` and a loop over each company's closes, then "
    "ranked with `rank(method=\"min\")` and sorted by sector, sector_rank, ticker.",
)
def whole_table(s):
    expected = [tuple(row[name] for name in COLUMNS) for row in reference(s)]
    s.expect_result(rows=expected, columns=COLUMNS, ordered=True)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.drawdown",
    feedback="A hidden company's lowest close is not its deepest fall: it fell by half from one high, later "
    "climbed far higher and then fell further, in percentage terms, from there. The trough is the day of "
    "the most negative drawdown from the running high, and the peak is the high that drawdown is measured "
    "from, not the highest close before the lowest price.",
)
def deepest_not_lowest(s):
    result, expected = hidden(s)
    compare(s, ["peak_date", "peak_close", "trough_date", "trough_close", "max_drawdown"],
            [row for row in expected if row["ticker"] == "KMP"], result=result)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.window_frames",
    feedback="A hidden company closes at its high, dips, closes at exactly the same high again, and only "
    "then begins its fall; later it climbs back to exactly that high. The peak is the last day at the high "
    "on or before the trough, so days_to_trough counts from there, and recovery means a close at or above "
    "the peak, so a close equal to it counts.",
)
def plateau_and_exact_recovery(s):
    result, expected = hidden(s)
    compare(s, ["peak_date", "days_to_trough", "trough_date", "recovery_date"],
            [row for row in expected if row["ticker"] == "GWC"], result=result)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.window_ranking",
    feedback="In a hidden case two companies in one sector fall by exactly the same amount. They share a "
    "rank, and the company after them is ranked as if both had been counted (3, 3, 5). ROW_NUMBER would "
    "invent a difference between them, and DENSE_RANK would not skip.",
)
def shared_rank(s):
    result, expected = hidden(s)
    compare(s, ["sector_rank"], [row for row in expected if row["sector"] == "Consumer Discretionary"], result=result)
