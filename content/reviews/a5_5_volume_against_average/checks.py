import math
import sqlite3

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["ticker", "date", "volume", "avg_prior_20", "volume_ratio"]


def reference(s):
    connection = sqlite3.connect(s.reference_path)
    try:
        rows = pd.read_sql_query("SELECT ticker, date, volume FROM prices WHERE ticker IN ('HVU', 'KGN')", connection)
    finally:
        connection.close()
    rows = rows.sort_values(["ticker", "date"], ignore_index=True)
    rows["avg_prior_20"] = rows.groupby("ticker")["volume"].transform(lambda v: v.rolling(20).mean().shift(1))
    rows["volume_ratio"] = rows["volume"] / rows["avg_prior_20"]

    def native(value):
        return None if pd.isna(value) else float(value)

    return [(str(r.ticker), str(r.date), int(r.volume), native(r.avg_prior_20), native(r.volume_ratio)) for r in rows.itertuples()]


def mine(s):
    if s.result is None:
        raise CheckFailed("Your SQL did not return any rows to check. The last statement should be a `SELECT`.")
    names = [c.lower() for c in s.result.columns]
    expect.true(names == COLUMNS, f"Your result has the columns ({', '.join(s.result.columns)}); Naledi asked for ({', '.join(COLUMNS)}).")
    return {(row[0], row[1]): row for row in s.result.rows}


def same(got, want):
    if want is None or got is None:
        return got is None and want is None
    return isinstance(got, (int, float)) and math.isclose(got, want, rel_tol=1e-9)


@check("avg_prior_20 averages the twenty days before, never the day itself", concept="sql.window_frames",
       feedback="`ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING` is the twenty rows before the current one. "
       "`19 PRECEDING AND CURRENT ROW` includes today, so a spike raises its own benchmark.")
def prior_days(s):
    got = mine(s)
    for ticker, day, volume, average, ratio in reference(s):
        row = got.get((ticker, day))
        expect.true(row is not None, f"Your result has no row for {ticker} on {day}.")
        if average is not None and not same(row[3], average):
            raise CheckFailed(f"{ticker}'s avg_prior_20 on {day} is {short(row[3])}; the average of its 20 previous volumes is {short(average)}.")


@check("NULL until twenty earlier days exist, for each company separately", category="edge", concept="sql.window_frames",
       feedback="Count the rows in the same frame and report the average only when there are twenty. With "
       "`PARTITION BY ticker` each company starts afresh, so KGN's first days are NULL too.")
def null_at_start(s):
    got = mine(s)
    for ticker, day, volume, average, ratio in reference(s):
        row = got.get((ticker, day))
        expect.true(row is not None, f"Your result has no row for {ticker} on {day}.")
        if average is None and row[3] is not None:
            raise CheckFailed(f"{ticker}'s avg_prior_20 on {day} is {short(row[3])}; fewer than 20 earlier days exist, so it should be NULL.")
        if not same(row[4], ratio):
            raise CheckFailed(f"{ticker}'s volume_ratio on {day} is {short(row[4])}; it should be {short(ratio)}.")


@check("The whole result, in the requested order", concept="sql.window_frames",
       feedback="These rows were computed in pandas with `rolling(20).mean().shift(1)` per company. Order by "
       "ticker, then date.")
def ordered(s):
    s.expect_result(rows=reference(s), columns=COLUMNS, ordered=True)
