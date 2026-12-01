import csv

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["account_id", "sector", "market_value", "weight"]


def label(value):
    if isinstance(value, pd.DataFrame):
        return "<DataFrame>"
    if isinstance(value, pd.Series):
        return "<Series>"
    return repr(value)


def call(s, name, *args):
    """Call the player's function with copies of the arguments; a failure names the call readably."""
    function = s.fn(name)
    try:
        return function(*[arg.copy() if isinstance(arg, (pd.Series, pd.DataFrame)) else arg for arg in args])
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        text = f"{name}({', '.join(label(arg) for arg in args)})"
        raise CheckFailed(f"`{text}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def frame_result(value, what, columns=None):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(value)} ({type(value).__name__}).")
    if columns is not None and list(value.columns) != columns:
        raise CheckFailed(f"The columns of `{what}` should be exactly {columns}, in that order; they are {list(value.columns)}.")
    return value


# ---- independent reference: the csv module and dicts -------------------------------------------------
def read_rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def frames():
    return pd.read_csv("holdings.csv"), pd.read_csv("securities.csv")


def reference_weights(holding_rows, security_rows):
    sector_of = {row["ticker"]: row["sector"] for row in security_rows}
    totals, account_totals = {}, {}
    for row in holding_rows:
        key = (row["account_id"], sector_of[row["ticker"]])
        value = float(row["market_value"])
        totals[key] = totals.get(key, 0.0) + value
        account_totals[row["account_id"]] = account_totals.get(row["account_id"], 0.0) + value
    return {key: (value, value / account_totals[key[0]]) for key, value in totals.items()}


def expect_weights(table, expected, what):
    keys = list(zip(table["account_id"], table["sector"]))
    if len(keys) != len(set(keys)):
        raise CheckFailed(f"`{what}` has more than one row for the same account and sector. Group by both keys.")
    missing = [key for key in expected if key not in set(keys)]
    extra = [key for key in keys if key not in expected]
    if missing or extra:
        first = (missing or extra)[0]
        raise CheckFailed(
            f"`{what}` should have {len(expected)} rows, one per account and sector held; it has {len(keys)}. "
            f"For example, {first} is {'missing' if missing else 'not expected'}."
        )
    for key, value, weight in zip(keys, table["market_value"], table["weight"]):
        want_value, want_weight = expected[key]
        expect.close(float(value), want_value, tol=0.005, what=f"the market_value for {key[0]} in {key[1]}")
        expect.close(float(weight), want_weight, tol=1e-9, what=f"the weight for {key[0]} in {key[1]}")


def expect_unchanged(s, name, *frames_given):
    copies = [frame.copy() for frame in frames_given]
    try:
        s.fn(name)(*frames_given)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{name}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    for before, after in zip(copies, frames_given):
        try:
            pd.testing.assert_frame_equal(after, before, check_exact=False)
        except AssertionError:
            raise CheckFailed(
                f"`{name}` changed a DataFrame it was given. `merge`, `groupby` and `sort_values` all return new "
                "tables; assigning a new column to an argument changes the caller's copy."
            ) from None


# ---- attach_securities ----------------------------------------------------------------------------
@check(
    "attach_securities: one row per holding, in order, with sector and currency",
    concept="ds.pandas_merge",
    feedback="A holding joined to the security master is many-to-one: each holding meets one master row, so "
    "the row count must not change. Select `ticker`, `sector` and `currency` from the master before "
    "merging, so that no other columns come along.",
)
def attach_rows(s):
    holdings, securities = frames()
    what = "attach_securities(holdings, securities)"
    book = frame_result(call(s, "attach_securities", holdings, securities), what)
    expect.equal(len(book), 607, what=f"len({what})")
    expect.equal(list(book.columns), list(holdings.columns) + ["sector", "currency"], what=f"list({what}.columns)")
    expect.equal(list(book["ticker"]), list(holdings["ticker"]), what=f"the tickers of {what}, in order")
    sector_of = {row["ticker"]: (row["sector"], row["currency"]) for row in read_rows("securities.csv")}
    for position in [0, 250, 606]:
        ticker = holdings["ticker"].iloc[position]
        expect.equal(
            (book["sector"].iloc[position], book["currency"].iloc[position]),
            sector_of[ticker],
            what=f"the sector and currency in row {position} ({ticker})",
        )


@check(
    "attach_securities refuses a security master that lists a ticker twice",
    category="edge",
    concept="ds.pandas_merge",
    feedback="With a ticker twice in the master, every holding of it meets two rows and is counted twice, "
    "with no error. `validate=\"many_to_one\"` checks that the right-hand keys are unique and raises a "
    "`MergeError` (a kind of `ValueError`) before a single row is built.",
)
def attach_duplicate(s):
    holdings, securities = frames()
    doubled = pd.concat([securities, securities.loc[securities["ticker"] == "ALD"]], ignore_index=True)
    try:
        result = s.fn("attach_securities")(holdings, doubled)
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`attach_securities` raised {type(exc).__name__}, not a ValueError: {exc}") from None
    rows = len(result) if isinstance(result, pd.DataFrame) else short(result)
    raise CheckFailed(
        "With Aldermoor (ALD) listed twice in the master, `attach_securities` returned instead of raising: "
        f"{rows} rows from 607 holdings."
    )


@check(
    "attach_securities keeps a holding whose ticker the master lacks",
    category="edge",
    concept="ds.pandas_merge",
    feedback="The default join is inner, which drops every holding whose ticker has no partner, silently. "
    "`how=\"left\"` keeps it, with NaN for its sector, where somebody can see it.",
)
def attach_missing(s):
    holdings, securities = frames()
    without = securities.loc[securities["ticker"] != "QLN"]
    what = "attach_securities(holdings, securities without QLN)"
    book = frame_result(call(s, "attach_securities", holdings, without), what)
    expect.equal(len(book), 607, what=f"len({what})")
    qln = book.loc[book["ticker"] == "QLN"]
    expect.true(len(qln) == int((holdings["ticker"] == "QLN").sum()), f"`{what}` lost the QLN holdings.")
    expect.true(bool(qln["sector"].isna().all()), f"In `{what}`, the QLN rows should have NaN as their sector.")


# ---- unmatched_tickers ----------------------------------------------------------------------------
@check(
    "unmatched_tickers: tickers held but missing from the master, sorted, each once",
    concept="ds.pandas_filtering",
    feedback="`indicator=True` adds a column `_merge`; the rows marked `\"left_only\"` are holdings with no "
    "partner in the master. A ticker held in several accounts appears on several rows, so remove the "
    "repeats (`set`) before sorting.",
)
def unmatched(s):
    holdings, securities = frames()
    expect.equal(call(s, "unmatched_tickers", holdings, securities), [], what="unmatched_tickers(holdings, securities)")
    extra = pd.DataFrame(
        {
            "account_id": ["ACC0003", "ACC0040", "ACC0003"],
            "ticker": ["NWX", "NWX", "BTR"],
            "quantity": [100, 250, 40],
            "average_cost": [12.5, 12.9, 88.0],
            "market_value": [1300.0, 3250.0, 3600.0],
        }
    )
    more = pd.concat([holdings, extra], ignore_index=True)
    without = securities.loc[securities["ticker"] != "QLN"]
    result = call(s, "unmatched_tickers", more, without)
    expect.true(isinstance(result, list), f"`unmatched_tickers` should return a list, but it returned {type(result).__name__}.")
    expect.equal([str(t) for t in result], ["BTR", "NWX", "QLN"], what="unmatched_tickers(...) for two new tickers and a master without QLN")


# ---- sector_weights -------------------------------------------------------------------------------
@check(
    "sector_weights: one row per account and sector, with the four columns",
    concept="ds.pandas_groupby",
    feedback="`groupby([\"account_id\", \"sector\"], as_index=False)[\"market_value\"].sum()` gives one row "
    "per pair, with the keys as ordinary columns. Without `as_index=False` the keys become the index and "
    "are not columns.",
)
def weights_shape(s):
    holdings, securities = frames()
    book = holdings.merge(securities[["ticker", "sector", "currency"]], on="ticker", how="left")
    what = "sector_weights(book)"
    table = frame_result(call(s, "sector_weights", book), what, COLUMNS)
    expect.equal(len(table), 392, what=f"len({what})")
    expect.equal(list(table.index), list(range(len(table))), what=f"list({what}.index)")


@check(
    "sector_weights: each account's weights sum to one, and every value is right",
    category="numerical",
    concept="fin.portfolio_weights",
    feedback="A weight is a value divided by the total it is a share of: here, the account's total. "
    "`groupby(\"account_id\")[\"market_value\"].transform(\"sum\")` puts that total on every row. Dividing "
    "by the whole column's sum gives shares of the firm instead, and mixes currencies.",
)
def weights_values(s):
    holdings, securities = frames()
    book = holdings.merge(securities[["ticker", "sector", "currency"]], on="ticker", how="left")
    what = "sector_weights(book)"
    table = frame_result(call(s, "sector_weights", book), what, COLUMNS)
    sums = {}
    for account, weight in zip(table["account_id"], table["weight"]):
        sums[account] = sums.get(account, 0.0) + float(weight)
    expect.equal(len(sums), 72, what="the number of accounts in the result")
    for account, total in sums.items():
        expect.close(total, 1.0, tol=1e-9, what=f"the sum of {account}'s weights")
    expect_weights(table, reference_weights(read_rows("holdings.csv"), read_rows("securities.csv")), what)


@check(
    "sector_weights: sorted by account, then by weight from largest to smallest",
    concept="ds.pandas_sorting",
    feedback="`sort_values([\"account_id\", \"weight\"], ascending=[True, False], ignore_index=True)` sorts by "
    "the first column and breaks ties with the second, each in its own direction, and numbers the rows "
    "afresh.",
)
def weights_order(s):
    holdings, securities = frames()
    book = holdings.merge(securities[["ticker", "sector", "currency"]], on="ticker", how="left")
    table = frame_result(call(s, "sector_weights", book), "sector_weights(book)", COLUMNS)
    rows = list(zip(table["account_id"], table["weight"]))
    for position, (earlier, later) in enumerate(zip(rows, rows[1:])):
        if earlier[0] > later[0] or (earlier[0] == later[0] and earlier[1] < later[1]):
            raise CheckFailed(
                f"Rows {position} and {position + 1} of `sector_weights(book)` are out of order: {earlier[0]} at "
                f"{earlier[1]:.4f} comes before {later[0]} at {later[1]:.4f}."
            )


# ---- concentrated ---------------------------------------------------------------------------------
@check(
    "concentrated: the account-sectors above the limit, largest first",
    concept="ds.pandas_filtering",
    feedback="`weights.query(\"weight > @limit\")` keeps the rows above the limit; `@` reads the Python "
    "variable `limit`. Then sort by weight, largest first, and number the rows afresh.",
)
def heavy(s):
    holdings, securities = frames()
    book = holdings.merge(securities[["ticker", "sector", "currency"]], on="ticker", how="left")
    reference = reference_weights(read_rows("holdings.csv"), read_rows("securities.csv"))
    rows = sorted(((w, k) for k, (v, w) in reference.items() if w > 0.40), reverse=True)
    table = book.groupby(["account_id", "sector"], as_index=False)["market_value"].sum()
    table["weight"] = [reference[(a, sct)][1] for a, sct in zip(table["account_id"], table["sector"])]
    what = "concentrated(weights, 0.40)"
    result = frame_result(call(s, "concentrated", table, 0.40), what, COLUMNS)
    expect.equal(len(result), len(rows), what=f"len({what})")
    expect.equal(
        list(zip(result["account_id"], result["sector"])),
        [key for _, key in rows],
        what=f"the (account, sector) pairs of {what}, in order",
    )
    expect.equal(list(result.index), list(range(len(result))), what=f"list({what}.index)")


@check(
    "None of the functions changes the tables it is given",
    category="quality",
    concept="ds.pandas_dataframe",
    feedback="Build new tables and return them. A column added to an argument (`book[\"weight\"] = ...`) "
    "changes the caller's DataFrame, and the next calculation that uses it starts from something else.",
)
def inputs_unchanged(s):
    holdings, securities = frames()
    expect_unchanged(s, "attach_securities", holdings, securities)
    expect_unchanged(s, "unmatched_tickers", holdings, securities)
    book = holdings.merge(securities[["ticker", "sector", "currency"]], on="ticker", how="left")
    expect_unchanged(s, "sector_weights", book)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_groupby",
    feedback="A hidden book has accounts whose several holdings share a sector, an account with a single "
    "holding, sectors whose names sort differently from their weights, and a limit that no weight "
    "exceeds. Weights are shares of each account's own total; an account with one holding has a weight "
    "of exactly one; and a filter that keeps nothing returns an empty table with the same columns.",
)
def small_book(s):
    book = pd.DataFrame(
        {
            "account_id": ["ACC9002", "ACC9001", "ACC9002", "ACC9002", "ACC9003", "ACC9001"],
            "ticker": ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"],
            "quantity": [10, 20, 30, 40, 50, 60],
            "average_cost": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
            "market_value": [300.0, 900.0, 100.0, 600.0, 5000.0, 100.0],
            "sector": ["Utilities", "Energy", "Utilities", "Banks", "Energy", "Energy"],
            "currency": ["ZAR", "GBP", "ZAR", "ZAR", "EUR", "GBP"],
        }
    )
    table = frame_result(call(s, "sector_weights", book), "sector_weights(...)", COLUMNS)
    expected = [("ACC9001", "Energy", 1000.0, 1.0), ("ACC9002", "Banks", 600.0, 0.6), ("ACC9002", "Utilities", 400.0, 0.4), ("ACC9003", "Energy", 5000.0, 1.0)]
    expect.equal(len(table), 4, what="the number of rows")
    for row, (account, sector, value, weight) in zip(range(4), expected):
        expect.equal((table["account_id"].iloc[row], table["sector"].iloc[row]), (account, sector), what=f"row {row}")
        expect.close(float(table["market_value"].iloc[row]), value, tol=1e-9, what=f"the value in row {row}")
        expect.close(float(table["weight"].iloc[row]), weight, tol=1e-12, what=f"the weight in row {row}")
    none = frame_result(call(s, "concentrated", table, 1.0), "concentrated(..., 1.0)", COLUMNS)
    expect.equal(len(none), 0, what="the rows above a limit of 1.0")
