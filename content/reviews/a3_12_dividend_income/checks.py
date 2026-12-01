import pandas as pd
import polars as pl

from qcheck import CheckFailed, check, expect

COLUMNS = ["year", "currency", "income", "payers"]


def reference():
    """pandas, independently."""
    frame = pd.read_parquet("transactions.parquet")
    dividends = frame[frame["type"] == "DIVIDEND"].copy()
    dividends["year"] = pd.to_datetime(dividends["date"]).dt.year
    table = dividends.groupby(["year", "currency"]).agg(income=("amount", "sum"), payers=("ticker", "nunique")).reset_index()
    return [(int(y), c, int(round(i * 100)), int(p)) for y, c, i, p in table.itertuples(index=False)]


def result(s, frame, what):
    got = s.call("dividend_income", frame)
    if not isinstance(got, pl.DataFrame):
        raise CheckFailed(f"`{what}` should return a Polars DataFrame, but it returned {type(got).__name__}.")
    if got.columns != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be exactly {COLUMNS}; they are {got.columns}.")
    return got


@check(
    "Income per year and currency agrees to the cent",
    concept="ds.polars_expressions",
    feedback="Keep only the DIVIDEND rows, take the year from the date, group by year and currency, and sum "
    "the amounts. `payers` counts different tickers with `n_unique()`.",
)
def totals(s):
    got = result(s, pl.read_parquet("transactions.parquet"), "dividend_income(transactions)")
    rows = sorted((int(y), c, int(round(i * 100)), int(p)) for y, c, i, p in got.rows())
    wanted = reference()
    expect.true(len(rows) == len(wanted), f"`dividend_income(transactions)` has {len(rows)} rows; there should be {len(wanted)}, one per year and currency.")
    for row, want in zip(rows, wanted):
        if row != want:
            raise CheckFailed(
                f"For {want[0]} {want[1]}, `dividend_income(transactions)` gives income {row[2] / 100:,.2f} and {row[3]} "
                f"payers; it should be {want[2] / 100:,.2f} and {want[3]} payers."
            )


@check(
    "Sorted by year then currency, with Int64 counts",
    concept="ds.polars_expressions",
    feedback="`group_by` does not keep an order: finish with `sort(\"year\", \"currency\")`. `dt.year()` and "
    "`n_unique()` return narrower integer types; cast both to `pl.Int64`.",
)
def order(s):
    got = result(s, pl.read_parquet("transactions.parquet"), "dividend_income(transactions)")
    keys = got.select("year", "currency").rows()
    expect.true(keys == sorted(keys), "The rows are not sorted by year and then currency.")
    expect.true(got.schema["year"] == pl.Int64 and got.schema["payers"] == pl.Int64, f"`year` is {got.schema['year']} and `payers` {got.schema['payers']}; both should be Int64.")


@check(
    "Payments are not payers, and other rows are ignored",
    category="edge",
    concept="ds.polars_expressions",
    feedback="Two payments from the same company are one payer. Rows of other types, such as a deposit, are not "
    "income.",
)
def hand_built(s):
    ledger = pl.DataFrame({
        "transaction_id": ["D1", "D2", "D3", "D4"],
        "account_id": ["ACC9001", "ACC9002", "ACC9001", "ACC9001"],
        "date": pl.Series(["2025-05-06", "2025-05-06", "2025-06-05", "2025-07-01"]).str.to_date(),
        "type": ["DIVIDEND", "DIVIDEND", "DIVIDEND", "DEPOSIT"],
        "ticker": ["BWS", "BWS", "ALD", None],
        "quantity": [1000, 500, 200, None],
        "price": [0.12, 0.12, 0.5, None],
        "amount": [120.0, 60.0, 100.0, 5000.0],
        "currency": ["GBP", "GBP", "GBP", "GBP"],
    })
    got = result(s, ledger, "dividend_income(ledger)")
    expect.equal(got.rows(), [(2025, "GBP", 280.0, 2)], what="dividend_income(ledger).rows()")
