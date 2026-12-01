import statistics
import time

import numpy as np
import pandas as pd
import polars as pl

from qcheck import CheckFailed, check, expect

COLUMNS = ["quarter", "adviser", "accounts", "fees_usd"]
_CACHE = {}


def polars_inputs():
    if "polars" not in _CACHE:
        _CACHE["polars"] = (
            pl.read_parquet("transactions.parquet"),
            pl.read_csv("accounts.csv"),
            pl.read_csv("clients.csv"),
            pl.read_csv("fx_rates.csv"),
        )
    return _CACHE["polars"]


def pandas_inputs():
    if "pandas" not in _CACHE:
        _CACHE["pandas"] = (
            pd.read_parquet("transactions.parquet"),
            pd.read_csv("accounts.csv"),
            pd.read_csv("clients.csv"),
            pd.read_csv("fx_rates.csv"),
        )
    return _CACHE["pandas"]


def pandas_revenue(transactions, accounts, clients, fx_rates):
    """The finance team's figures: a straightforward pandas version, written independently."""
    fees = transactions.loc[transactions["type"] == "FEE", ["account_id", "date", "currency", "amount"]].copy()
    fees["date"] = pd.to_datetime(fees["date"])
    rates = fx_rates.assign(date=pd.to_datetime(fx_rates["date"]))
    fees = fees.merge(accounts[["account_id", "client_id"]], on="account_id").merge(clients[["client_id", "adviser"]], on="client_id")
    fees = fees.merge(rates, on=["date", "currency"], how="left")
    fees["usd_per_unit"] = np.where(fees["currency"] == "USD", 1.0, fees["usd_per_unit"])
    fees["usd"] = -fees["amount"] * fees["usd_per_unit"]
    fees["quarter"] = fees["date"].dt.to_period("Q").astype(str)
    table = fees.groupby(["quarter", "adviser"]).agg(accounts=("account_id", "nunique"), fees_usd=("usd", "sum")).reset_index()
    table["fees_usd"] = table["fees_usd"].round(2)
    return table


def reference():
    if "reference" not in _CACHE:
        _CACHE["reference"] = pandas_revenue(*pandas_inputs())
    return _CACHE["reference"]


def result_of(s, *args, what):
    try:
        result = s.call("revenue_by_adviser", *args)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise
    if isinstance(result, pl.LazyFrame):
        raise CheckFailed(f"`{what}` returned a LazyFrame. Collect it before returning: the partners want the figures.")
    if not isinstance(result, pl.DataFrame):
        raise CheckFailed(f"`{what}` should return a Polars DataFrame, but it returned {type(result).__name__}.")
    if result.columns != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be exactly {COLUMNS}, in that order; they are {result.columns}.")
    return result


def as_cents(frame):
    """quarter, adviser, accounts and whole cents, so that equality is exact."""
    return [(q, a, int(n), int(round(f * 100))) for q, a, n, f in frame.select(COLUMNS).rows()]


def expect_same(got, expected, what):
    rows, wanted = as_cents(got), [(q, a, int(n), int(round(f * 100))) for q, a, n, f in expected[COLUMNS].itertuples(index=False)]
    if len(rows) != len(wanted):
        raise CheckFailed(f"`{what}` has {len(rows)} rows; there should be {len(wanted)}, one per quarter and adviser.")
    for got_row, want_row in zip(sorted(rows), sorted(wanted)):
        if got_row[:2] != want_row[:2]:
            raise CheckFailed(f"`{what}` has a row for {got_row[0]}, {got_row[1]}; the next expected row is {want_row[0]}, {want_row[1]}.")
        if got_row[2] != want_row[2]:
            raise CheckFailed(f"`{what}` counts {got_row[2]} accounts for {got_row[0]}, {got_row[1]}; the finance team counts {want_row[2]}.")
        if got_row[3] != want_row[3]:
            raise CheckFailed(
                f"`{what}` has fees_usd {got_row[3] / 100:,.2f} for {got_row[0]}, {got_row[1]}; the finance team's "
                f"figure is {want_row[3] / 100:,.2f}."
            )


def hand_ledger(include_rate=True):
    """Two advisers' accounts: one in USD, one in GBP; three fees, two of them from one account in one quarter."""
    transactions = pl.DataFrame({
        "transaction_id": ["Z1", "Z2", "Z3", "Z4"],
        "account_id": ["ACC9101", "ACC9101", "ACC9102", "ACC9102"],
        "date": pl.Series(["2025-03-31", "2025-03-31", "2025-06-30", "2025-06-30"]).str.to_date(),
        "type": ["FEE", "FEE", "FEE", "DEPOSIT"],
        "ticker": pl.Series([None, None, None, None], dtype=pl.String),
        "quantity": pl.Series([None, None, None, None], dtype=pl.Int64),
        "price": pl.Series([None, None, None, None], dtype=pl.Float64),
        "amount": [-1_000.00, -500.25, -2_000.00, 90_000.00],
        "currency": ["USD", "USD", "GBP", "GBP"],
    })
    accounts = pl.DataFrame({"account_id": ["ACC9101", "ACC9102"], "client_id": ["C901", "C902"], "account_type": ["advisory", "trust"], "currency": ["USD", "GBP"], "opened": ["2024-01-02", "2024-01-02"]})
    clients = pl.DataFrame({"client_id": ["C901", "C902"], "name": ["Test A", "Test B"], "segment": ["HNW", "HNW"], "base_currency": ["USD", "GBP"], "risk_profile": ["balanced", "balanced"], "onboarded": ["2024-01-02", "2024-01-02"], "adviser": ["Priya Nair", "Henrik Aasen"]})
    rates = {"date": ["2025-06-30", "2025-06-27"], "currency": ["GBP", "GBP"], "usd_per_unit": [1.25, 1.24]}
    if not include_rate:
        rates = {"date": ["2025-06-27"], "currency": ["GBP"], "usd_per_unit": [1.24]}
    return transactions, accounts, clients, pl.DataFrame(rates)


@check(
    "One row per quarter and adviser, the four columns, sorted",
    concept="ds.polars_expressions",
    feedback="`group_by` returns groups in no particular order: sort by `quarter` then `adviser` before you "
    "return. The quarter label is the year, `Q` and the quarter number, such as \"2026Q3\".",
)
def shape(s):
    got = result_of(s, *polars_inputs(), what="revenue_by_adviser(transactions, accounts, clients, fx_rates)")
    keys = got.select("quarter", "adviser").rows()
    expect.true(keys == sorted(keys), "The rows are not sorted by quarter and then adviser.")
    expect.true(got.height == 72, f"There should be 72 rows, twelve quarters for six advisers; there are {got.height}.")
    expect.true(got.schema["accounts"] == pl.Int64, f"`accounts` is {got.schema['accounts']}; the specification asks for Int64.")
    expect.true(keys[0] == ("2023Q4", "Camille Laurent"), f"The first row should be 2023Q4, Camille Laurent; it is {keys[0]}.")


@check(
    "Every figure agrees to the cent with the finance team's pandas calculation",
    category="numerical",
    concept="ds.testing_helpers",
    feedback="Convert each fee at its own date's rate before summing, sum in Float64, and round the total to "
    "the cent at the end. If whole groups of figures are about half what they should be, check what happens to "
    "fees in US dollars, which have no row in `fx_rates`.",
)
def to_the_cent(s):
    got = result_of(s, *polars_inputs(), what="revenue_by_adviser(transactions, accounts, clients, fx_rates)")
    expect_same(got, reference(), "revenue_by_adviser(transactions, accounts, clients, fx_rates)")


@check(
    "Camille Laurent's first quarter: 10 accounts, 75,364.71 US dollars",
    concept="ds.pandas_groupby",
    feedback="`accounts` is the number of different accounts charged in the quarter, `n_unique()`, not the "
    "number of fee rows.",
)
def one_row(s):
    got = result_of(s, *polars_inputs(), what="revenue_by_adviser(transactions, accounts, clients, fx_rates)")
    row = got.filter((pl.col("quarter") == "2023Q4") & (pl.col("adviser") == "Camille Laurent"))
    expect.true(row.height == 1, "There should be exactly one row for 2023Q4 and Camille Laurent.")
    expect.equal(int(row["accounts"][0]), 10, what="accounts for 2023Q4, Camille Laurent")
    expect.close(float(row["fees_usd"][0]), 75_364.71, tol=0.001, what="fees_usd for 2023Q4, Camille Laurent")


@check(
    "No more than ten times as long as a straightforward pandas version",
    category="efficiency",
    concept="ds.benchmarking",
    feedback="Both versions are timed the same way: one warm-up run, then the median of five, on inputs already "
    "in memory. Polars need not win on six thousand rows. To be ten times slower, a version has to repeat work: "
    "filtering the whole ledger once per fee, or calling Python once per row.",
)
def not_slow(s):
    player = s.fn("revenue_by_adviser")
    tx, accounts, clients, rates = polars_inputs()
    p_tx, p_accounts, p_clients, p_rates = pandas_inputs()

    def median_time(fn, *args):
        fn(*args)
        runs = []
        for _ in range(5):
            start = time.perf_counter()
            fn(*args)
            runs.append(time.perf_counter() - start)
        return statistics.median(runs)

    theirs = median_time(player, tx, accounts, clients, rates)
    pandas_time = median_time(pandas_revenue, p_tx, p_accounts, p_clients, p_rates)
    budget = 10 * pandas_time + 0.05
    expect.true(
        theirs <= budget,
        f"`revenue_by_adviser` takes a median of {theirs * 1000:.1f} ms; the pandas version takes {pandas_time * 1000:.1f} ms, "
        f"so the limit is {budget * 1000:.1f} ms.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_merge",
    feedback="A hidden ledger has an adviser whose only account is in US dollars. `fx_rates` has no rows for "
    "US dollars, so an inner join drops those fees without a word. Keep every fee (a left join) and use a rate "
    "of 1.0 for US dollars.",
)
def dollar_fees(s):
    got = s.call("revenue_by_adviser", *hand_ledger())
    expect.true(isinstance(got, pl.DataFrame), "revenue_by_adviser should return a Polars DataFrame")
    expect.equal(as_cents(got), [("2025Q1", "Priya Nair", 1, 150025), ("2025Q2", "Henrik Aasen", 1, 250000)], what="the hand-built ledger's revenue")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.memory_dtypes",
    feedback="A hidden run passes a compacted ledger whose text columns are Categorical, while the account, "
    "client and rate tables have String keys. Polars will not join a Categorical key to a String one: cast the "
    "keys (or compare categoricals through `cast(pl.String)`) before joining.",
)
def compacted(s):
    tx, accounts, clients, rates = polars_inputs()
    small = tx.with_columns(pl.col("account_id", "type", "ticker", "currency").cast(pl.Categorical))
    got = s.call("revenue_by_adviser", small, accounts, clients, rates)
    expect.true(isinstance(got, pl.DataFrame), "revenue_by_adviser should return a Polars DataFrame")
    expect_same(got, reference(), "the result on the compacted ledger")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.polars_expressions",
    feedback="A hidden run passes the ledger as a LazyFrame, as `pl.scan_parquet` gives it. `.lazy()` turns "
    "either kind into a plan, and `collect()` at the end turns the plan into the DataFrame to return.",
)
def lazy_input(s):
    tx, accounts, clients, rates = polars_inputs()
    got = s.call("revenue_by_adviser", tx.lazy(), accounts, clients, rates)
    expect.true(isinstance(got, pl.DataFrame), "Given a LazyFrame, revenue_by_adviser should still return a collected Polars DataFrame.")
    expect_same(got, reference(), "the result from a LazyFrame")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.polars_expressions",
    feedback="A hidden ledger has a fee in a currency other than US dollars on a date with no rate. Left alone, "
    "a null rate makes that fee vanish from the sum. The specification asks for ValueError instead: check for "
    "missing rates after the join and before you add anything up.",
)
def missing_rate(s):
    expect.raises(ValueError, s.fn("revenue_by_adviser"), *hand_ledger(include_rate=False), what="revenue_by_adviser on a ledger with a missing rate")
