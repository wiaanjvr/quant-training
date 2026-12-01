from qcheck import check, expect


def _rows(s, *names):
    """The player's last result as a list of dicts, provided it has every named column."""
    result = s.result
    expect.true(result is not None and len(result) > 0, "run a query that returns rows")
    lowered = [c.lower() for c in result.columns]
    for name in names:
        expect.true(name in lowered, f"the result needs a column called `{name}`")
    return [dict(zip(lowered, row)) for row in result.rows]


@check("the window kept every row")
def e1(s):
    rows = _rows(s, "date", "ticker", "close", "average_close")
    tickers = {row["ticker"] for row in rows}
    expect.true(s.sql_uses("over"), "compute `average_close` with `OVER (PARTITION BY ticker)`")
    expect.true(len(rows) > len(tickers), "keep one row per day, not one per company")
    for ticker in tickers:
        closes = [row["close"] for row in rows if row["ticker"] == ticker]
        mean = sum(closes) / len(closes)
        for row in rows:
            if row["ticker"] == ticker:
                expect.true(
                    isinstance(row["average_close"], (int, float)) and abs(row["average_close"] - mean) < 1e-6,
                    "`average_close` should be the company's average over the rows shown",
                )


@check("LAG without PARTITION BY borrowed another company's close")
def e2(s):
    rows = _rows(s, "date", "ticker", "close", "previous_close")
    ordered = sorted(rows, key=lambda row: (row["ticker"], row["date"]))
    crossed = any(
        later["ticker"] != earlier["ticker"]
        and later["previous_close"] is not None
        and abs(later["previous_close"] - earlier["close"]) < 1e-9
        for earlier, later in zip(ordered, ordered[1:])
    )
    expect.true(crossed, "use `LAG(close) OVER (ORDER BY ticker, date)`, with no PARTITION BY, on two companies")


@check("a running balance with a ROWS frame and a tiebreaker")
def e3(s):
    rows = _rows(s, "transaction_id", "date", "amount", "balance")
    ordered = sorted(rows, key=lambda row: row["transaction_id"])
    dates = [row["date"] for row in ordered]
    expect.true(len(set(dates)) < len(dates), "show an account with more than one transaction on a day")
    running = 0.0
    for row in ordered:
        running += row["amount"]
        expect.true(
            isinstance(row["balance"], (int, float)) and abs(row["balance"] - running) < 0.005,
            "`balance` should be the balance after each transaction: use ROWS and order by date, transaction_id",
        )


@check("three ranking functions side by side")
def e4(s):
    rows = _rows(s, "adviser", "clients", "by_row_number", "by_rank", "by_dense_rank")
    expect.true(len(rows) >= 3, "rank every adviser")
    expect.true(
        any(row["by_rank"] != row["by_dense_rank"] for row in rows),
        "show `RANK()` and `DENSE_RANK()` side by side on the advisers' client counts",
    )
