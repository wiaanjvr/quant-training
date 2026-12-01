import math
import sqlite3

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["currency", "month_end", "usd_per_unit", "change"]


def reference(s):
    connection = sqlite3.connect(s.reference_path)
    try:
        rates = pd.read_sql_query("SELECT date, currency, usd_per_unit FROM fx_rates", connection)
    finally:
        connection.close()
    rates = rates.sort_values(["currency", "date"])
    ends = rates.loc[rates.groupby(["currency", rates["date"].str[:7]])["date"].idxmax()].sort_values(["currency", "date"])
    ends["change"] = ends.groupby("currency")["usd_per_unit"].pct_change(fill_method=None)
    ends = ends.dropna(subset=["change"])
    return [(str(r.currency), str(r.date), float(r.usd_per_unit), float(r.change)) for r in ends.itertuples()]


def mine(s):
    if s.result is None:
        raise CheckFailed("Your SQL did not return any rows to check. The last statement should be a `SELECT`.")
    names = [c.lower() for c in s.result.columns]
    expect.true(names == COLUMNS, f"Your result has the columns ({', '.join(s.result.columns)}); Camille asked for ({', '.join(COLUMNS)}).")
    return {(row[0], row[1]): row for row in s.result.rows}


@check("Month ends from the data, after each currency's first", concept="sql.lag_lead",
       feedback="A month end is the latest date with a rate in its calendar month. The first month end has no "
       "earlier one to compare with, so it is left out.")
def month_ends(s):
    got = sorted(mine(s))
    want = sorted((row[0], row[1]) for row in reference(s))
    missing = [key for key in want if key not in got]
    extra = [key for key in got if key not in want]
    if extra and all(day == "2023-11-30" for _, day in extra):
        raise CheckFailed(
            f"Your result has a change for {extra[0][0]} on 2023-11-30, its first month end. Its LAG reached back "
            "into another currency's rates: partition the window by currency."
        )
    expect.true(not extra, f"Your result has a row for {short(extra[:1])}, which is not a month end after the first.")
    expect.true(not missing, f"Your result has no row for {short(missing[:1])}.")


@check("change runs from one month-end rate to the next, per currency", concept="sql.lag_lead",
       feedback="Compute `LAG` over the month-end rows only, partitioned by currency. Over every business day, "
       "the previous row is yesterday, and the 'change' is one day's move.")
def changes(s):
    got = mine(s)
    for currency, day, rate, change in reference(s):
        row = got.get((currency, day))
        expect.true(row is not None, f"Your result has no row for {currency} on {day}.")
        value = row[3]
        expect.true(
            isinstance(value, (int, float)) and math.isclose(value, change, rel_tol=1e-9, abs_tol=1e-12),
            f"{currency}'s change on {day} is {short(value)}; it should be {short(change)}.",
        )


@check("The whole result, in the requested order", concept="sql.lag_lead",
       feedback="Order by currency, then month_end; these rows were computed in pandas with `pct_change`.")
def ordered(s):
    s.expect_result(rows=reference(s), columns=COLUMNS, ordered=True)
