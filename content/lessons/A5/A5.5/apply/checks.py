import math
import sqlite3

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["month_end", "sector", "ticker", "close", "monthly_return", "sector_rank", "tercile"]

# The last trading day of every month after the first, read off the data by hand (2023-11-30 is the first
# month end and has nothing before it). Twelve of them are not the last calendar day of their month.
MONTH_ENDS = [
    "2023-12-29", "2024-01-31", "2024-02-29", "2024-03-29", "2024-04-30", "2024-05-31", "2024-06-28",
    "2024-07-31", "2024-08-30", "2024-09-30", "2024-10-31", "2024-11-29", "2024-12-31", "2025-01-31",
    "2025-02-28", "2025-03-31", "2025-04-30", "2025-05-30", "2025-06-30", "2025-07-31", "2025-08-29",
    "2025-09-30", "2025-10-31", "2025-11-28", "2025-12-31", "2026-01-30", "2026-02-27", "2026-03-31",
    "2026-04-30", "2026-05-29", "2026-06-30", "2026-07-31", "2026-08-31", "2026-09-30", "2026-10-30",
]

# The month ends above that are also the last calendar day of their month.
CALENDAR_ENDS = {
    "2024-01-31", "2024-02-29", "2024-04-30", "2024-05-31", "2024-07-31", "2024-09-30", "2024-10-31",
    "2024-12-31", "2025-01-31", "2025-02-28", "2025-03-31", "2025-04-30", "2025-06-30", "2025-07-31",
    "2025-09-30", "2025-10-31", "2025-12-31", "2026-03-31", "2026-04-30", "2026-06-30", "2026-07-31",
    "2026-08-31", "2026-09-30",
}

# Technology on 29 March 2024, worked by hand from the closes on 29 February and 29 March.
TECHNOLOGY_MARCH_2024 = [
    ("2024-03-29", "Technology", "ALD", 40.76, 40.76 / 43.82 - 1, 1, 1),
    ("2024-03-29", "Technology", "CSM", 14.83, 14.83 / 16.04 - 1, 2, 1),
    ("2024-03-29", "Technology", "QLN", 91.79, 91.79 / 102.08 - 1, 3, 2),
    ("2024-03-29", "Technology", "BWS", 5.38, 5.38 / 6.55 - 1, 4, 2),
    ("2024-03-29", "Technology", "HLD", 14.25, 14.25 / 18.12 - 1, 5, 3),
    ("2024-03-29", "Technology", "VRC", 54.12, 54.12 / 74.76 - 1, 6, 3),
]

_CACHE: dict = {}


def show(value):
    """A value as a learner reading SQL output would expect to see it."""
    return "NULL" if value is None else short(value)


# ---------------------------------------------------------------- the independent reference (pandas)


def load_prices(path):
    connection = sqlite3.connect(path)
    try:
        return pd.read_sql_query(
            "SELECT p.date, p.ticker, p.close, s.sector FROM prices AS p JOIN securities AS s ON s.ticker = p.ticker",
            connection,
        )
    finally:
        connection.close()


def ntile(count, buckets):
    """The bucket of each position 0..count-1, dealt as SQL's NTILE deals them."""
    small, extra = divmod(count, buckets)
    result = []
    for bucket in range(1, buckets + 1):
        result.extend([bucket] * (small + (1 if bucket <= extra else 0)))
    return result


def league(prices):
    """Tobias's table computed with pandas: month ends from the data, pct_change, rank(method='min')."""
    prices = prices.sort_values(["ticker", "date"], ignore_index=True)
    month = prices["date"].str[:7]
    month_ends = prices.groupby(month)["date"].max()
    table = prices[prices["date"].isin(set(month_ends))].copy()
    table["monthly_return"] = table.groupby("ticker")["close"].pct_change(fill_method=None)
    table["daily_return"] = prices.groupby("ticker")["close"].pct_change(fill_method=None).loc[table.index]
    table = table.dropna(subset=["monthly_return"]).rename(columns={"date": "month_end"})
    groups = table.groupby(["month_end", "sector"])["monthly_return"]
    table["sector_rank"] = groups.rank(method="min", ascending=False).astype(int)
    table = table.sort_values(["month_end", "sector", "monthly_return", "ticker"], ascending=[True, True, False, True])
    table["tercile"] = 0
    for _, index in table.groupby(["month_end", "sector"], sort=False).groups.items():
        table.loc[index, "tercile"] = ntile(len(index), 3)
    table = table.sort_values(["month_end", "sector", "sector_rank", "ticker"], ignore_index=True)
    rows = []
    for record in table.to_dict("records"):
        rows.append({
            "month_end": str(record["month_end"]), "sector": str(record["sector"]), "ticker": str(record["ticker"]),
            "close": float(record["close"]), "monthly_return": float(record["monthly_return"]),
            "sector_rank": int(record["sector_rank"]), "tercile": int(record["tercile"]),
            "daily_return": float(record["daily_return"]),
        })
    return rows


def reference(s):
    if "rows" not in _CACHE:
        _CACHE["rows"] = league(load_prices(s.reference_path))
    return _CACHE["rows"]


def literal(rows):
    return [tuple(row[name] for name in COLUMNS) for row in rows]


# ---------------------------------------------------------------- reading the player's result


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


def keyed(s, *names):
    values = {}
    for row in player_rows(s, "month_end", "ticker", *names):
        key = (row["month_end"], row["ticker"])
        if key in values:
            raise CheckFailed(
                f"{row['ticker']} appears more than once on {row['month_end']}. Each company should have one row "
                "per month end: check the joins."
            )
        values[key] = row
    return values


def same(got, want, rel=1e-9):
    if want is None or got is None:
        return got is None and want is None
    if isinstance(got, bool) or not isinstance(got, (int, float)):
        return False
    return math.isclose(got, want, rel_tol=rel, abs_tol=1e-12)


def aligned(s, *names):
    """Pairs of (reference row, player row), after confirming every expected row is present."""
    mine = keyed(s, *names)
    pairs = []
    for row in reference(s):
        key = (row["month_end"], row["ticker"])
        if key not in mine:
            raise CheckFailed(f"Your result has no row for {row['ticker']} on {row['month_end']}.")
        pairs.append((row, mine[key]))
    return pairs


class Result:
    def __init__(self, columns, rows):
        self.columns, self.rows = columns, rows


def run_on_copy(s, prepare):
    """Run the player's statements on a private copy of the untouched database, changed by `prepare`."""
    source = sqlite3.connect(s.reference_path)
    copy = sqlite3.connect(":memory:", isolation_level=None)
    try:
        source.backup(copy)
    finally:
        source.close()
    prepare(copy)
    result = None
    try:
        for statement in s.statements:
            cursor = copy.execute(statement)
            if cursor.description is not None:
                result = Result([d[0] for d in cursor.description], [tuple(r) for r in cursor.fetchall()])
        prices = pd.read_sql_query(
            "SELECT p.date, p.ticker, p.close, s.sector FROM prices AS p JOIN securities AS s ON s.ticker = p.ticker", copy
        )
    except sqlite3.Error as error:
        raise CheckFailed(f"Your query failed on a copy of the database with one change: {error}") from None
    finally:
        copy.close()
    if result is None:
        raise CheckFailed("Your SQL did not return any rows to check. The last statement should be a `SELECT`.")
    return result, prices


# ---------------------------------------------------------------- checks


@check(
    "The columns Tobias asked for, in his order",
    concept="sql.window_ranking",
    feedback="Name every column exactly as the specification does, with `AS`, and list them in its order.",
)
def columns(s):
    player_rows(s)
    expect.true(
        [c.lower() for c in s.result.columns] == COLUMNS,
        f"Your result has the columns ({', '.join(s.result.columns)}); the specification asks for "
        f"({', '.join(COLUMNS)}), in that order.",
    )


@check(
    "Month ends are the last trading day of each month, from the second month end on",
    concept="sql.lag_lead",
    feedback="A month end is the latest date in `prices` within its calendar month: `MAX(date)` grouped by "
    "`strftime('%Y-%m', date)`. Calendar arithmetic gives days such as 31 March 2024, a Sunday, on which "
    "nothing traded.",
)
def month_ends(s):
    found = sorted({row["month_end"] for row in player_rows(s, "month_end")})
    if "2023-11-30" in found:
        raise CheckFailed(
            "Your result includes 2023-11-30, the first month end in the data. It has no earlier month end to "
            "measure a return from, so it is left out."
        )
    not_trading = [day for day in found if day not in MONTH_ENDS]
    if not_trading:
        raise CheckFailed(
            f"Your month ends include {not_trading[0]}, which is not the last trading day of its month"
            + (f" ({len(not_trading)} such dates in all)." if len(not_trading) > 1 else ".")
        )
    missing = [day for day in MONTH_ENDS if day not in found]
    if missing and all(day not in CALENDAR_ENDS for day in missing):
        raise CheckFailed(
            f"Your result has no rows for {len(missing)} month ends, among them {missing[0]}. Each is a month whose "
            "last calendar day was not a trading day: your month ends come from the calendar, not from the data."
        )
    expect.true(not missing, f"Your result has no rows for the month end {missing[0] if missing else ''}.")


@check(
    "One row per company per month end: 60 companies on 35 month ends",
    concept="sql.window_ranking",
    feedback="Every company appears on every month end after the first. A window adds a column; if rows are "
    "missing, a filter or a join is removing them.",
)
def one_row_each(s):
    mine = keyed(s)
    expect.equal(len(mine), 2100, what="the number of (month end, company) rows")
    aligned(s)


@check(
    "monthly_return runs from one month-end close to the next",
    category="numerical",
    concept="sql.lag_lead",
    feedback="`LAG` takes the previous row of its partition. Over every trading day, the previous row is "
    "yesterday; over month-end rows only, it is the previous month end. Reduce the table to month ends "
    "first, then take the `LAG`.",
)
def monthly_return(s):
    pairs = aligned(s, "monthly_return")
    daily = sum(1 for want, got in pairs if same(got["monthly_return"], want["daily_return"], rel=1e-7))
    if daily > len(pairs) / 2:
        raise CheckFailed(
            "Your monthly_return is each company's return over the last day of the month, not over the month: "
            "LAG ran over every trading day and the month ends were picked out afterwards."
        )
    for want, got in pairs:
        if not same(got["monthly_return"], want["monthly_return"]):
            raise CheckFailed(
                f"{want['ticker']} on {want['month_end']} has monthly_return {show(got['monthly_return'])}; "
                f"it should be {show(want['monthly_return'])}."
            )


@check(
    "Each sector is ranked separately on each month end",
    concept="sql.window_ranking",
    feedback="The ranking window needs `PARTITION BY month_end, sector`. Partitioned by sector alone, a "
    "company is ranked against its sector's every month at once.",
)
def ranks_per_sector_month(s):
    groups: dict = {}
    for row in player_rows(s, "month_end", "sector", "sector_rank"):
        if row["month_end"] not in MONTH_ENDS:
            continue  # the month-end check reports dates that do not belong
        groups.setdefault((row["month_end"], row["sector"]), []).append(row["sector_rank"])
    for (month_end, sector), ranks in sorted(groups.items()):
        if sorted(ranks) != list(range(1, len(ranks) + 1)):
            raise CheckFailed(
                f"{sector} on {month_end} has the ranks {sorted(ranks)[:8]}{'...' if len(ranks) > 8 else ''}; "
                f"its {len(ranks)} companies should be ranked 1 to {len(ranks)}."
            )


@check(
    "Rank 1 is the best return in the sector",
    concept="sql.window_ranking",
    feedback="A league table puts the best first: order the ranking window by `monthly_return DESC`.",
)
def rank_direction(s):
    for want, got in aligned(s, "sector_rank"):
        if got["sector_rank"] != want["sector_rank"]:
            raise CheckFailed(
                f"{want['ticker']} ranks {show(got['sector_rank'])} in {want['sector']} on {want['month_end']}; "
                f"its return of {want['monthly_return']:.4f} places it {want['sector_rank']}."
            )


@check(
    "Terciles hold two companies each, best first",
    concept="sql.window_ranking",
    feedback="`NTILE(3)` over each month end and sector, ordered by return from best to worst, deals six "
    "companies into three buckets of two. Bucket 1 is the top third.",
)
def terciles(s):
    for want, got in aligned(s, "tercile"):
        if got["tercile"] != want["tercile"]:
            raise CheckFailed(
                f"{want['ticker']} is in tercile {show(got['tercile'])} of {want['sector']} on "
                f"{want['month_end']}; ranked {want['sector_rank']} of 6, it belongs in tercile {want['tercile']}."
            )


@check(
    "Equal returns share a rank, and alphabetical order splits them between terciles",
    category="edge",
    concept="sql.window_ranking",
    feedback="This check copies ALD's closes onto BWS, so that the two Technology companies return exactly "
    "the same every month. `RANK` gives them the same rank and skips the next (1, 1, 3); `ROW_NUMBER` "
    "would separate them for no reason and `DENSE_RANK` would not skip. `NTILE` needs `ticker` as a "
    "tiebreaker, so that ALD, first alphabetically, always takes the higher tercile.",
)
def ties(s):
    def twin(connection):
        connection.execute(
            "UPDATE prices SET close = (SELECT a.close FROM prices AS a WHERE a.ticker = 'ALD' AND a.date = prices.date) "
            "WHERE ticker = 'BWS'"
        )

    result, prices = run_on_copy(s, twin)
    expected = {(row["month_end"], row["ticker"]): row for row in league(prices)}
    for got in player_rows(s, "month_end", "sector", "ticker", "sector_rank", "tercile", result=result):
        want = expected.get((got["month_end"], got["ticker"]))
        if want is None or got["sector"] != "Technology":
            continue
        if got["sector_rank"] != want["sector_rank"]:
            pair = expected[(got["month_end"], "ALD")]["sector_rank"]
            raise CheckFailed(
                f"With BWS's closes made equal to ALD's, on {got['month_end']} ALD and BWS share rank {pair}, and "
                f"{got['ticker']} should rank {want['sector_rank']}; yours ranks it {show(got['sector_rank'])}."
            )
        if got["tercile"] != want["tercile"]:
            raise CheckFailed(
                f"With BWS's closes made equal to ALD's, {got['ticker']} is in tercile {show(got['tercile'])} on "
                f"{got['month_end']}; it should be in tercile {want['tercile']}."
            )


@check(
    "Technology on 29 March 2024, worked by hand",
    concept="fin.simple_return",
    feedback="Each return is the 29 March close over the 29 February close, minus one: ALD 40.76 / 43.82 - 1.",
)
def technology_march(s):
    rows = [row for row in player_rows(s, *COLUMNS) if row["month_end"] == "2024-03-29" and row["sector"] == "Technology"]
    rows.sort(key=lambda row: (row["sector_rank"] if isinstance(row["sector_rank"], int) else 99, str(row["ticker"])))
    expect.equal(len(rows), 6, what="the number of Technology rows on 2024-03-29")
    for got, want in zip(rows, TECHNOLOGY_MARCH_2024):
        expected = dict(zip(COLUMNS, want))
        for name in COLUMNS:
            if not (same(got[name], expected[name]) if isinstance(expected[name], float) else got[name] == expected[name]):
                raise CheckFailed(
                    f"On 2024-03-29 the Technology row ranked {expected['sector_rank']} should be {short(want)}; "
                    f"yours is {short(tuple(got[n] for n in COLUMNS))}."
                )


@check(
    "The whole table, in the specified order, agrees with an independent pandas calculation",
    category="numerical",
    concept="ds.pandas_pct_change",
    feedback="These rows were built in pandas: the last date of each month, `pct_change(fill_method=None)` "
    "per company, `rank(method=\"min\", ascending=False)` per sector and month. Then sorted by month_end, "
    "sector, sector_rank, ticker.",
)
def whole_table(s):
    s.expect_result(rows=literal(reference(s)), columns=COLUMNS, ordered=True)
