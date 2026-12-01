from pathlib import Path

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

STATEMENT = "custodian_positions_2026-10-31.csv"
FEED = "prices_feed_with_gaps.csv"
EXPORT = "transactions_export.csv"

POSITION_COLUMNS = ["line", "account_id", "ticker", "cause"]
PRICE_COLUMNS = ["date", "ticker", "feed_close", "master_close", "cause"]
TRANSACTION_COLUMNS = ["line", "transaction_id", "cause"]

# The custodian's statement, as the manifest records its planted defects.
POSITIONS_EXPECTED = [
    (10, "ACC0001", "HXR", "missing price"),
    (15, "ACC0002", "FEL", "duplicate"),
    (56, "ACC0008", "CGP", "missing price"),
    (59, "ACC0006", "DNP", "duplicate"),
    (135, "ACC0016", "FEL", "missing price"),
    (293, "ACC0034", "BMH", "ticker format"),
    (353, "ACC0036", "RVD", "duplicate"),
    (421, "ACC0048", "YRP", "ticker format"),
    (484, "ACC0057", "YRP", "ticker format"),
    (505, "ACC0061", "CGP", "ticker format"),
    (533, "ACC0063", "MMU", "ticker format"),
    (576, "ACC0069", "DNP", "missing price"),
    (587, "ACC0070", "HRL", "ticker format"),
]

PRICE_COUNTS = {"unadjusted split": 130, "missing row": 15, "missing close": 10, "stale": 5, "fat finger": 3}
PRICE_SAMPLES = [
    ("2025-11-17", "NGB", 434.36, 217.18, "unadjusted split"),
    ("2025-11-21", "PNF", None, 35.25, "missing row"),
    ("2025-12-11", "SBT", 677.90, 67.79, "fat finger"),
    ("2026-01-07", "GRB", None, 14.10, "missing close"),
    ("2026-03-18", "AMM", 1817.30, 181.73, "fat finger"),
    ("2026-05-15", "NGB", 437.14, 218.57, "unadjusted split"),
    ("2026-06-26", "HVU", 337.07, 338.61, "stale"),
    ("2026-07-02", "HVU", 337.07, 333.86, "stale"),
    ("2026-10-08", "PNF", 4.38, 43.80, "fat finger"),
]

DUPLICATE_LINES = [15, 16, 50, 68, 72]
FEE_SIGN_LINES = [
    84, 85, 86, 87, 88, 89, 93, 94, 97, 100, 101, 103, 106, 108, 110, 112, 113, 114, 115, 119, 120, 121,
    122, 123, 124, 128, 129, 131, 134, 136, 140, 145, 147, 148, 154, 155,
]

CLEAN_FIRST = (
    "Clean before you compare. A ticker written ` YRP` or `Cgp` is the same security as `YRP` or `CGP`: "
    "match on the cleaned ticker, then report the untidy spelling as `ticker format`. A position listed "
    "twice is matched once, and its second copy is the `duplicate`. Quantities carry thousands separators "
    "and `n/a` stands for a missing price: neither is a discrepancy in itself."
)
PRICE_CAUSES = (
    "Every master close for the feed's tickers between its first and last dates is compared with the "
    "feed's close for the same date and ticker. Test the causes in the order the brief gives them: a "
    "missing row or close first, then a split the vendor did not apply (the feed's close divided by the "
    "ratio agrees with the master to the cent), then a power-of-ten keying error, then a stale repeat of "
    "the feed's previous close."
)
TRANSACTION_CAUSES = (
    "Read the amount as the number it is: `USD -12,500.00` is -12500.0, and the code and separators are "
    "formatting, not a discrepancy. Match each export row to ours by transaction_id. The second copy of a "
    "transaction_id is the `duplicate`; a fee written as a positive amount where ours is negative is a "
    "`fee sign`."
)

_cache = {}


# ---- helpers -------------------------------------------------------------------------------

def plain(value):
    """A table cell as a plain Python value, so that rows can be compared and printed."""
    if value is None or value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, float) and np.isnan(value):
        return None
    if isinstance(value, pd.Timestamp):
        return str(value.date())
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        number = float(value)
        return int(number) if number.is_integer() and abs(number) < 1e6 else round(number, 6)
    return value


def table(s, name, *args, columns, what):
    """Call one of the player's functions and check that it returned a table with these columns."""
    result = s.call(name, *args)
    if result is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(result)} ({type(result).__name__}).")
    if list(result.columns) != columns:
        raise CheckFailed(f"`{what}` should have exactly the columns {columns}, in that order; it has {list(result.columns)}.")
    if not result.index.equals(pd.RangeIndex(len(result))):
        raise CheckFailed(f"`{what}` should have a fresh index, 0, 1, 2, ...: call `reset_index(drop=True)` after sorting.")
    return result


def rows_of(result, columns):
    return [tuple(plain(value) for value in row) for row in result[columns].itertuples(index=False, name=None)]


def same_rows(found, expected, what):
    """Compare two lists of rows, naming the first missing and the first unexpected row."""
    if found == expected:
        return
    missing = [row for row in expected if row not in found]
    extra = [row for row in found if row not in expected]
    parts = [f"`{what}` has {len(found)} rows; it should have {len(expected)}."]
    if missing:
        parts.append(f"Missing, for example: {missing[0]}.")
    if extra:
        parts.append(f"Not expected, for example: {extra[0]}.")
    if not missing and not extra:
        parts = [f"`{what}` has the right rows in the wrong order. The order is part of the specification."]
    raise CheckFailed(" ".join(parts))


def frame_unchanged(before, after):
    return before.equals(after) and list(before.columns) == list(after.columns) and before.index.equals(after.index)


def write(path, text):
    Path(path).write_text(text, encoding="utf-8")
    return path


def positions_real(s):
    if "positions" not in _cache:
        holdings = pd.read_csv("holdings.csv")
        _cache["positions"] = table(
            s, "reconcile_positions", STATEMENT, holdings, columns=POSITION_COLUMNS,
            what=f'reconcile_positions("{STATEMENT}", holdings)',
        )
    return _cache["positions"]


def prices_real(s):
    if "prices" not in _cache:
        _cache["prices"] = table(
            s, "reconcile_prices", FEED, pd.read_csv("prices.csv"), pd.read_csv("corporate_actions.csv"),
            columns=PRICE_COLUMNS, what=f'reconcile_prices("{FEED}", prices, actions)',
        )
    return _cache["prices"]


def transactions_real(s):
    if "transactions" not in _cache:
        _cache["transactions"] = table(
            s, "reconcile_transactions", EXPORT, pd.read_csv("transactions.csv"), columns=TRANSACTION_COLUMNS,
            what=f'reconcile_transactions("{EXPORT}", transactions)',
        )
    return _cache["transactions"]


# ---- positions -----------------------------------------------------------------------------

@check("Positions: thirteen discrepancies in the custodian's statement, each with its line and cause",
       concept="ds.data_cleaning", feedback=CLEAN_FIRST)
def positions_found(s):
    result = positions_real(s)
    same_rows(rows_of(result, POSITION_COLUMNS), POSITIONS_EXPECTED, "reconcile_positions(...)")


@check(
    "Positions: a statement whose control total disagrees with its own rows stops with an AssertionError",
    concept="se.assertions",
    feedback="The TOTAL line is the custodian's own count of the shares it holds for us, duplicates not "
    "counted. When the rows do not add up to it, a row has been lost or invented on the way, and nothing "
    "this function reports could be trusted: `assert` the totals agree, with a message, before comparing "
    "anything.",
)
def positions_control_total(s):
    lines = Path(STATEMENT).read_text(encoding="utf-8").splitlines()
    # A transfer that lost one position on the way: the TOTAL line still counts it.
    write("statement_short.csv", "\n".join(lines[:200] + lines[201:]) + "\n")
    error = expect.raises(
        AssertionError, s.fn("reconcile_positions"), "statement_short.csv", pd.read_csv("holdings.csv"),
        what='reconcile_positions("statement_short.csv", holdings) for a statement with one position missing',
    )
    expect.true(str(error).strip() != "", "The AssertionError should carry a message that says which totals disagree.")
    result = positions_real(s)
    expect.true(len(result) == 13, "The real statement's control total agrees with its rows once the duplicates "
                "are left out, so it must not stop.")


# ---- prices ----------------------------------------------------------------------------------

@check("Prices: 163 discrepancies between the vendor's feed and the master, by cause",
       concept="ds.pandas_merge", feedback=PRICE_CAUSES)
def prices_by_cause(s):
    result = prices_real(s)
    counts = {key: int(value) for key, value in result["cause"].value_counts().items()}
    if counts != PRICE_COUNTS:
        raise CheckFailed(
            f"The causes in `reconcile_prices(...)` add up to {counts}; they should be {PRICE_COUNTS}."
        )


@check(
    "Prices: each discrepancy shows the feed's close beside the master's, sorted by date and ticker",
    concept="ds.missing_data",
    feedback="`feed_close` is the close the vendor sent (missing where it sent none), `master_close` the "
    "master's. `date` holds dates, not text. Sort by date, then ticker, and renumber the index.",
)
def prices_rows(s):
    result = prices_real(s)
    expect.true(
        pd.api.types.is_datetime64_any_dtype(result["date"]),
        f"The `date` column should hold dates (datetime64), but its dtype is {result['date'].dtype}.",
    )
    ordered = result.sort_values(["date", "ticker"], kind="stable").reset_index(drop=True)
    expect.true(result[["date", "ticker"]].equals(ordered[["date", "ticker"]]),
                "The rows should be sorted by date and then by ticker.")
    found = {(plain(r[0]), r[1]): r for r in rows_of(result, PRICE_COLUMNS)}
    for date, ticker, feed_close, master_close, cause in PRICE_SAMPLES:
        row = found.get((date, ticker))
        expect.true(row is not None, f"There should be a row for {ticker} on {date} ({cause}).")
        expect.equal(row[4], cause, what=f"the cause for {ticker} on {date}")
        if feed_close is None and cause != "unadjusted split":
            expect.true(row[2] is None, f"The feed sent no close for {ticker} on {date}, so `feed_close` should be missing (NaN), not {row[2]!r}.")
        elif feed_close is not None:
            expect.close(row[2], feed_close, tol=1e-6, what=f"feed_close for {ticker} on {date}")
        if master_close is not None:
            expect.close(row[3], master_close, tol=1e-6, what=f"master_close for {ticker} on {date}")


# ---- transactions ----------------------------------------------------------------------------

@check("Transactions: five duplicates and thirty-six fees with the wrong sign, and nothing else",
       concept="ds.data_cleaning", feedback=TRANSACTION_CAUSES)
def transactions_found(s):
    result = transactions_real(s)
    found = rows_of(result, TRANSACTION_COLUMNS)
    others = [row for row in found if row[2] not in ("duplicate", "fee sign")]
    if others:
        raise CheckFailed(
            f"`reconcile_transactions(...)` reports {len(others)} rows that are neither duplicates nor fee signs, "
            f"for example {others[0]}. If they are amounts written with a currency code, read the number first."
        )
    expected = sorted([(line, "duplicate") for line in DUPLICATE_LINES] + [(line, "fee sign") for line in FEE_SIGN_LINES])
    same_rows([(row[0], row[2]) for row in found], expected, "(line, cause) of reconcile_transactions(...)")
    expect.equal(found[0][1], "T005898", what="the transaction_id on line 15")


@check(
    "Our records and the calendar are left exactly as they were given",
    category="quality",
    concept="ds.pandas_merge",
    feedback="The DataFrames you are given are the firm's records, read once and shared. Work on copies, "
    "or build new frames with `merge` and `assign`: never add columns to, or sort, the ones passed in.",
)
def inputs_untouched(s):
    holdings, prices = pd.read_csv("holdings.csv"), pd.read_csv("prices.csv")
    transactions, actions = pd.read_csv("transactions.csv"), pd.read_csv("corporate_actions.csv")
    given = {"holdings": holdings.copy(), "prices": prices.copy(), "transactions": transactions.copy(), "actions": actions.copy()}
    for name, args in [
        ("reconcile_positions", (STATEMENT, holdings)),
        ("reconcile_prices", (FEED, prices, actions)),
        ("reconcile_transactions", (EXPORT, transactions)),
    ]:
        try:
            s.fn(name)(*args)
        except Exception as error:  # noqa: BLE001
            raise CheckFailed(f"`{name}(...)` raised {type(error).__name__}: {error}") from None
    for label, frame in [("holdings", holdings), ("prices", prices), ("transactions", transactions), ("actions", actions)]:
        expect.true(frame_unchanged(given[label], frame), f"`{label}` was changed by the reconciliation.")


# ---- hidden cases ------------------------------------------------------------------------------

@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_merge",
    feedback="A hidden statement contains breaks the real one does not: a position only in our book, a "
    "position only at the custodian, a quantity that differs, a market value that differs, a duplicate "
    "whose second copy is spelled untidily, and an untidy ticker on a row that also lacks a price. Every "
    "position on either side must be accounted for (an outer comparison, not a left one), one cause per "
    "row in the order the brief gives, and positions missing at the custodian come last, by account and "
    "ticker, with no line number.",
)
def positions_hidden(s):
    header = (
        "Vale & Harrow Private Wealth - custodian position statement\n"
        "Positions as at close of business 27/11/2026; report generated 28/11/2026 06:15\n"
        "Account,Ticker,Security Name,Currency,Quantity,Average Cost,Price,Market Value,Price Date\n"
    )
    body = (
        'ACC0101,ALD,Aldermoor Systems,USD,"1,000",40.0000,66.43,66430.00,27/11/2026\n'
        'ACC0101,NGB,Northgate Brewing,USD,"2,000",100.0000,218.20,436400.00,27/11/2026\n'
        "ACC0101,KSC,Kestrel Capital,USD,500,60.0000,164.90,82450.00,27/11/2026\n"
        'ACC0101, ald ,Aldermoor Systems,USD,"1,000",40.0000,66.43,66430.00,27/11/2026\n'
        "ACC0102,pnf,Pennant Financial,USD,800,30.0000,n/a,n/a,27/11/2026\n"
        "ACC0102,ZZQ,Unknown Holdings,USD,300,10.0000,12.00,3600.00,27/11/2026\n"
        "ACC0102,qln ,Quillon Networks,USD,250,90.0000,116.80,29200.00,27/11/2026\n"
        'TOTAL,,,,"4,850",,,,\n'
    )
    write("statement_hidden.csv", header + body)
    ours = pd.DataFrame(
        {
            "account_id": ["ACC0100", "ACC0101", "ACC0101", "ACC0101", "ACC0102", "ACC0102", "ACC0103"],
            "ticker": ["BWS", "ALD", "KSC", "NGB", "PNF", "QLN", "JNF"],
            "quantity": [700, 1000, 500, 2500, 800, 250, 120],
            "average_cost": [9.0, 40.0, 60.0, 100.0, 30.0, 90.0, 100.0],
            "market_value": [7413.0, 66430.0, 82500.0, 545500.0, 35040.0, 29200.0, 15912.0],
        }
    )
    result = table(s, "reconcile_positions", "statement_hidden.csv", ours, columns=POSITION_COLUMNS,
                   what="reconcile_positions(...)")
    same_rows(
        rows_of(result, POSITION_COLUMNS),
        [
            (5, "ACC0101", "NGB", "quantity"),
            (6, "ACC0101", "KSC", "market value"),
            (7, "ACC0101", "ALD", "duplicate"),
            (8, "ACC0102", "PNF", "missing price"),
            (9, "ACC0102", "ZZQ", "not in our books"),
            (10, "ACC0102", "QLN", "ticker format"),
            (None, "ACC0100", "BWS", "missing at custodian"),
            (None, "ACC0103", "JNF", "missing at custodian"),
        ],
        "reconcile_positions(...)",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.outlier_rules",
    feedback="A hidden feed has differences the real one does not: a close keyed a hundred times too "
    "large, a three-for-one split whose divided closes agree only to the cent, a split the vendor had "
    "already applied (which is not a discrepancy at all), a repeat of the previous close, a difference "
    "with no other explanation (`other`), and a feed row on a date the master has no close for (`not in "
    "master`). The master's dates arrive as text and the feed's rows in no particular order.",
)
def prices_hidden(s):
    dates = ["2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-06"]
    master_closes = {
        "AAA": [100.00, 100.50, 100.00, 99.80, 99.90],
        "BBB": [45.10, 45.20, 45.00, 45.30, 45.25],
        "CCC": [30.00, 30.33, 30.67, 31.00, 31.10],
        "DDD": [10.00, 10.05, 10.10, 10.20, 10.15],
        "EEE": [50.00, 50.40, 50.90, 50.30, 50.60],
    }
    feed_closes = {
        "AAA": [100.00, 100.50, 101.50, 99.80, 99.90],
        "BBB": [45.10, 4520.00, 45.00, 45.30, 45.25],
        "CCC": [90.00, 91.00, 92.00, 31.00, 31.10],
        "DDD": [10.00, 10.05, 10.10, 10.20, 10.15],
        "EEE": [50.00, 50.00, 50.90, 50.30, 50.60],
    }
    master = pd.DataFrame(
        [(d, t, c, 1000) for t, closes in master_closes.items() for d, c in zip(dates, closes)
         if not (t == "AAA" and d == "2026-03-06")],
        columns=["date", "ticker", "close", "volume"],
    )
    feed = pd.DataFrame(
        [(d, t, c, 1000) for t, closes in feed_closes.items() for d, c in zip(dates, closes)],
        columns=["date", "ticker", "close", "volume"],
    ).sample(frac=1.0, random_state=7)
    feed.to_csv("feed_hidden.csv", index=False)
    actions = pd.DataFrame(
        {"ticker": ["CCC", "DDD", "ZZZ"], "effective_date": ["2026-03-05", "2026-03-04", "2026-03-03"],
         "ratio": [3.0, 2.0, 5.0], "description": ["3-for-1 share split", "2-for-1 share split", "5-for-1 share split"]}
    )
    master_copy = master.copy()
    result = table(s, "reconcile_prices", "feed_hidden.csv", master, actions, columns=PRICE_COLUMNS,
                   what="reconcile_prices(...)")
    expect.true(frame_unchanged(master_copy, master), "The master was changed.")
    found = [(row[0], row[1], row[4]) for row in rows_of(result, PRICE_COLUMNS)]
    same_rows(
        found,
        [
            ("2026-03-02", "CCC", "unadjusted split"),
            ("2026-03-03", "BBB", "fat finger"),
            ("2026-03-03", "CCC", "unadjusted split"),
            ("2026-03-03", "EEE", "stale"),
            ("2026-03-04", "AAA", "other"),
            ("2026-03-04", "CCC", "unadjusted split"),
            ("2026-03-06", "AAA", "not in master"),
        ],
        "reconcile_prices(...)",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_index",
    feedback="A hidden export has breaks the real one does not: one of our transactions that the export "
    "lacks, an export row we have no record of, an amount that differs by more than its sign, and a "
    "transaction whose timestamp falls on a different date from ours. A transaction of ours from another "
    "month is not missing from this month's export. The second copy of a repeated row is the duplicate, "
    "whatever else is wrong with it.",
)
def transactions_hidden(s):
    write(
        "export_hidden.csv",
        "transaction_id,account_id,timestamp,type,ticker,quantity,price,amount,currency\n"
        'T100001,ACC0101,2026-10-01T09:00:00Z,DEPOSIT,,,,"USD 250,000.00",USD\n'
        "T100002,ACC0101,2026-10-02T10:15:00Z,BUY,ALD,1000,66.43,-66430.00,USD\n"
        "T100003,ACC0101,2026-10-05T11:00:00Z,FEE,,,,1250.00,USD\n"
        'T100004,ACC0102,2026-10-06T12:00:00Z,SELL,KSC,100,164.90,"USD 16,940.00",USD\n'
        "T100003,ACC0101,2026-10-05T11:00:00Z,FEE,,,,1250.00,USD\n"
        'T100005,ACC0102,2026-10-08T15:00:00Z,WITHDRAWAL,,,,"USD -40,000.00",USD\n'
        "T100099,ACC0103,2026-10-09T08:30:00Z,DEPOSIT,,,,5000.00,USD\n"
        'T100006,ACC0104,2026-10-12T16:20:00Z,FEE,,,,"EUR -3,210.81",EUR\n',
    )
    ours = pd.DataFrame(
        {
            "transaction_id": ["T100000", "T100001", "T100002", "T100003", "T100004", "T100005", "T100006", "T100007"],
            "account_id": ["ACC0101", "ACC0101", "ACC0101", "ACC0101", "ACC0102", "ACC0102", "ACC0104", "ACC0104"],
            "date": ["2026-09-30", "2026-10-01", "2026-10-02", "2026-10-05", "2026-10-06", "2026-10-07", "2026-10-12", "2026-10-20"],
            "type": ["DEPOSIT", "DEPOSIT", "BUY", "FEE", "SELL", "WITHDRAWAL", "FEE", "DEPOSIT"],
            "ticker": [None, None, "ALD", None, "KSC", None, None, None],
            "quantity": [None, None, 1000.0, None, 100.0, None, None, None],
            "price": [None, None, 66.43, None, 164.90, None, None, None],
            "amount": [10000.0, 250000.0, -66430.0, -1250.0, 16490.0, -40000.0, -3210.81, 75000.0],
            "currency": ["USD", "USD", "USD", "USD", "USD", "USD", "EUR", "EUR"],
        }
    )
    result = table(s, "reconcile_transactions", "export_hidden.csv", ours, columns=TRANSACTION_COLUMNS,
                   what="reconcile_transactions(...)")
    same_rows(
        rows_of(result, TRANSACTION_COLUMNS),
        [
            (4, "T100003", "fee sign"),
            (5, "T100004", "amount"),
            (6, "T100003", "duplicate"),
            (7, "T100005", "date"),
            (8, "T100099", "not in our books"),
            (None, "T100007", "missing from export"),
        ],
        "reconcile_transactions(...)",
    )
