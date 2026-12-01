import numpy as np
import pandas as pd
import polars as pl

from qcheck import CheckFailed, check, expect

BPS = {"HNW": {"discretionary": 100, "advisory": 65, "trust": 80}, "UHNW": {"discretionary": 70, "advisory": 45, "trust": 55}}
COLUMNS = ["account_id", "fee_date", "value", "bps", "active_days", "quarter_days", "expected_fee", "charged_fee"]
_CACHE = {}


def inputs():
    """The inputs as the brief reads them. Polars frames are immutable, so they can be shared."""
    if "inputs" not in _CACHE:
        _CACHE["inputs"] = (
            pl.scan_parquet("transactions.parquet"),
            pl.scan_parquet("prices.parquet"),
            pl.read_csv("accounts.csv", try_parse_dates=True),
            pl.read_csv("clients.csv", try_parse_dates=True),
            pl.DataFrame([{"segment": s, "account_type": a, "bps": b} for s, d in BPS.items() for a, b in d.items()]).sort("segment", "account_type"),
        )
    return _CACHE["inputs"]


def reference():
    """Independent pandas route: cash by comparing transaction ids, holdings by merge and groupby."""
    if "reference" in _CACHE:
        return _CACHE["reference"]
    tx = pd.read_parquet("transactions.parquet")
    prices = pd.read_parquet("prices.parquet")
    accounts = pd.read_csv("accounts.csv", parse_dates=["opened"])
    clients = pd.read_csv("clients.csv")
    tx["date"] = pd.to_datetime(tx["date"])
    prices["date"] = pd.to_datetime(prices["date"])
    fees = tx.loc[tx["type"] == "FEE", ["account_id", "date", "transaction_id", "amount"]].rename(
        columns={"date": "fee_date", "transaction_id": "fee_id", "amount": "charged"}
    )
    paired = tx.merge(fees, on="account_id")
    cash = paired[paired["transaction_id"] < paired["fee_id"]].groupby(["account_id", "fee_date"])["amount"].sum().rename("cash_before")
    trades = paired[paired["type"].isin(["BUY", "SELL"]) & (paired["date"] <= paired["fee_date"])].copy()
    trades["signed"] = np.where(trades["type"] == "BUY", trades["quantity"], -trades["quantity"])
    positions = trades.groupby(["account_id", "fee_date", "ticker"])["signed"].sum().reset_index()
    positions = positions.merge(prices[["date", "ticker", "close"]], left_on=["fee_date", "ticker"], right_on=["date", "ticker"])
    holdings = (positions["signed"] * positions["close"]).groupby([positions["account_id"], positions["fee_date"]]).sum().rename("holdings")
    out = fees.set_index(["account_id", "fee_date"]).join(cash).join(holdings)
    out["cash_before"] = out["cash_before"].fillna(0.0)
    out["holdings"] = out["holdings"].fillna(0.0)
    out = out.reset_index().merge(accounts, on="account_id").merge(clients[["client_id", "segment"]], on="client_id")
    out["value"] = out["cash_before"] + out["holdings"]
    out["bps"] = [BPS[s][a] for s, a in zip(out["segment"], out["account_type"])]
    quarter = out["fee_date"].dt.to_period("Q")
    first = quarter.dt.start_time
    out["quarter_days"] = (quarter.dt.end_time.dt.normalize() - first).dt.days + 1
    out["active_days"] = np.minimum((out["fee_date"] - np.maximum(out["opened"], first)).dt.days + 1, out["quarter_days"])
    out["expected_fee"] = (out["value"] * out["bps"] / 10_000 / 4 * out["active_days"] / out["quarter_days"]).round(2)
    out["charged_fee"] = -out["charged"]
    out["charged"] = out["charged_fee"]
    out = out.sort_values(["account_id", "fee_date"]).reset_index(drop=True)
    _CACHE["reference"] = out
    return out


def run_of(s):
    """The player's fee_run on the brief's inputs, checked for shape."""
    if "run" in _CACHE:
        return _CACHE["run"]
    what = "fee_run(transactions, prices, accounts, clients, schedule)"
    try:
        run = s.call("fee_run", *inputs())
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise
    if isinstance(run, pl.LazyFrame):
        raise CheckFailed(f"`{what}` returned a LazyFrame. Finish the chain with `.collect()` so that it returns a DataFrame.")
    if not isinstance(run, pl.DataFrame):
        raise CheckFailed(f"`{what}` should return a Polars DataFrame, but it returned {type(run).__name__}.")
    if run.columns != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be exactly {COLUMNS}, in that order; they are {run.columns}.")
    if run.height != 797:
        raise CheckFailed(f"`{what}` has {run.height} rows; there are 797 fees. A join that drops or repeats rows is the usual cause.")
    _CACHE["run"] = run
    return run


def lazy_result(s, name, *args, what):
    try:
        result = s.call(name, *args)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise
    if isinstance(result, pl.DataFrame):
        raise CheckFailed(f"`{what}` returned a DataFrame: something in it called `collect()`. Return the LazyFrame; only `fee_run` collects.")
    if not isinstance(result, pl.LazyFrame):
        raise CheckFailed(f"`{what}` should return a LazyFrame, but it returned {type(result).__name__}.")
    return result.collect()


def plain(value):
    value = float(value)
    return int(value) if value.is_integer() else value


def compare(got, expected, keys, columns, what, tol=1e-6, missing_is_zero=False):
    """Compare a Polars frame with the pandas reference by key, using pandas.testing."""
    missing = [c for c in keys + columns if c not in got.columns]
    if missing:
        raise CheckFailed(f"`{what}` has no column {missing[0]}; its columns are {got.columns}.")
    actual = got.select(keys + columns).to_pandas()
    actual["fee_date"] = pd.to_datetime(actual["fee_date"])
    wanted = expected[keys + columns].sort_values(keys).reset_index(drop=True)
    if missing_is_zero:
        extra = actual.merge(wanted[keys], on=keys, how="left", indicator=True)
        extra = extra[extra["_merge"] == "left_only"]
        if len(extra):
            raise CheckFailed(f"`{what}` has a row for {extra.iloc[0]['account_id']} on {extra.iloc[0]['fee_date']:%Y-%m-%d}, which is not one of that account's fee dates.")
        if actual.duplicated(keys).any():
            raise CheckFailed(f"`{what}` has more than one row for the same account and fee date: group by both before you return.")
        actual = wanted[keys].merge(actual, on=keys, how="left").fillna({c: 0.0 for c in columns})
    actual = actual.sort_values(keys).reset_index(drop=True)
    if len(actual) != len(wanted):
        raise CheckFailed(f"`{what}` has {len(actual)} rows; it should have {len(wanted)}.")
    for column in columns:
        try:
            pd.testing.assert_series_equal(actual[column].astype(float), wanted[column].astype(float), check_exact=False, atol=tol, rtol=0, check_names=False)
        except AssertionError:
            wrong = (actual[column].astype(float) - wanted[column].astype(float)).abs() > tol
            row = int(np.argmax(wrong.to_numpy()))
            raise CheckFailed(
                f"`{what}` has the wrong `{column}` for {actual.loc[row, 'account_id']} on "
                f"{actual.loc[row, 'fee_date']:%Y-%m-%d}: {plain(actual.loc[row, column])!r}, where it should be {plain(wanted.loc[row, column])!r}."
            ) from None


@check(
    "fee_schedule: six rows of segment, account type and basis points",
    concept="ds.polars_expressions",
    feedback="`json.load` the manifest, take `\"fee_schedule_bps\"`, which maps segment to account type to "
    "basis points, and build one row per pair. Sort by `segment` then `account_type`.",
)
def schedule(s):
    got = s.call("fee_schedule", "manifest.json")
    expect.true(isinstance(got, pl.DataFrame), f"`fee_schedule(\"manifest.json\")` should return a Polars DataFrame, not {type(got).__name__}.")
    expected = inputs()[4]
    expect.true(got.columns == ["segment", "account_type", "bps"], f"The columns should be segment, account_type, bps; they are {got.columns}.")
    expect.equal(got.rows(), expected.rows(), what='fee_schedule("manifest.json").rows()')


@check(
    "fee_rows: a lazy plan giving the cash just before each fee",
    concept="ds.polars_expressions",
    feedback="Sort by transaction_id, then `pl.col(\"amount\").cum_sum().over(\"account_id\")` is the cash after "
    "each row within its account; subtract the row's own amount to get the cash before it. Keep the result "
    "lazy: no `collect()` inside the function.",
)
def fee_rows_values(s):
    got = lazy_result(s, "fee_rows", inputs()[0], what="fee_rows(transactions)")
    compare(got, reference(), ["account_id", "fee_date"], ["cash_before", "charged"], "fee_rows(transactions).collect()")


@check(
    "holdings_value: shares held on each fee date, valued at that day's close",
    concept="ds.pandas_groupby",
    feedback="Pair each trade with every fee date of its account (`join` on `account_id`), keep trades on or "
    "before the fee date, total the signed quantities per ticker, then value them at the close on the fee "
    "date and total per account and date. A sale is a negative quantity.",
)
def holdings(s):
    transactions, prices = inputs()[0], inputs()[1]
    fees = pl.scan_parquet("transactions.parquet").filter(pl.col("type") == "FEE").select(
        "account_id", pl.col("date").alias("fee_date"), pl.lit(0.0).alias("cash_before"), (-pl.col("amount")).alias("charged")
    )
    got = lazy_result(s, "holdings_value", transactions, fees, prices, what="holdings_value(transactions, fees, prices)")
    compare(got, reference(), ["account_id", "fee_date"], ["holdings"], "holdings_value(transactions, fees, prices).collect()", tol=1e-5, missing_is_zero=True)


@check(
    "fee_run: 797 rows, the eight columns, sorted by account and fee date",
    concept="ds.polars_expressions",
    feedback="`group_by` and `join` do not keep any particular row order, so `sort(\"account_id\", \"fee_date\")` "
    "before `collect()`. Select exactly the eight columns, in the order the brief lists them.",
)
def run_shape(s):
    run = run_of(s)
    keys = run.select("account_id", "fee_date").rows()
    expect.true(keys == sorted(keys), "`fee_run(...)` is not sorted by account_id and then fee_date.")


@check(
    "fee_run: every value agrees with an independent pandas calculation",
    category="numerical",
    concept="ds.pandas_merge",
    feedback="The value is the cash just before the fee plus the holdings at that day's close. An account with "
    "no shares has no row in `holdings_value`, so the left join leaves a null that must count as zero.",
)
def run_values(s):
    compare(run_of(s), reference(), ["account_id", "fee_date"], ["value", "bps", "active_days", "quarter_days"], "fee_run(...)")


@check(
    "Every recomputed fee equals the fee charged, to the cent",
    category="numerical",
    concept="ds.testing_helpers",
    feedback="The fee is value times bps over 10,000, over 4, times the active share of the quarter, rounded to "
    "two places. Keep everything in Float64: Float32 values lose cents on the larger accounts.",
)
def reconciles(s):
    run = run_of(s)
    expected = reference()
    got = run.select("account_id", "fee_date", "expected_fee", "charged_fee").to_pandas()
    got["fee_date"] = pd.to_datetime(got["fee_date"])
    merged = got.merge(expected[["account_id", "fee_date", "expected_fee"]], on=["account_id", "fee_date"], suffixes=("", "_reference"))
    expect.true(len(merged) == 797, "`fee_run(...)` should have one row for each of the 797 fee dates in the ledger.")
    cents = (merged["expected_fee"] * 100).round().astype("int64")
    wrong = merged[cents != (merged["expected_fee_reference"] * 100).round().astype("int64")]
    if len(wrong):
        row = wrong.iloc[0]
        raise CheckFailed(
            f"{len(wrong)} of 797 `expected_fee` values differ from the reference; the first is {row['account_id']} on "
            f"{row['fee_date']:%Y-%m-%d}: {float(row['expected_fee'])!r} where it should be {float(row['expected_fee_reference'])!r}."
        )
    charged = (merged["charged_fee"] * 100).round().astype("int64")
    expect.true(bool((cents == charged).all()), "Your `charged_fee` column does not hold the fees charged: it should be minus the FEE amount.")


@check(
    "Accounts that opened part-way through a quarter pay for their active days only",
    category="edge",
    concept="ds.polars_expressions",
    feedback="Active days run from the later of the opening date and the quarter's first day to the fee date, "
    "inclusive: `(fee_date - max_horizontal(opened, quarter_start)).dt.total_days() + 1`. The fee date is the "
    "last business day, so even a full quarter can have fewer active days than days in the quarter.",
)
def pro_rata(s):
    run = run_of(s)
    for account_id, day, active, length in [("ACC0072", "2026-06-30", 7, 91), ("ACC0001", "2023-12-29", 59, 92), ("ACC0001", "2024-03-29", 89, 91)]:
        row = run.filter((pl.col("account_id") == account_id) & (pl.col("fee_date").cast(pl.String) == day))
        expect.true(row.height == 1, f"`fee_run(...)` should have one row for {account_id} on {day}.")
        expect.equal(int(row["active_days"][0]), active, what=f"active_days for {account_id} on {day}")
        expect.equal(int(row["quarter_days"][0]), length, what=f"quarter_days for {account_id} on {day}")


@check(
    "Money stays in Float64",
    category="quality",
    concept="ds.polars_expressions",
    feedback="A Float32 holds about seven significant digits, which is not enough for a rand account worth "
    "hundreds of millions to be right to the cent.",
)
def float64(s):
    run = run_of(s)
    for column in ["value", "expected_fee", "charged_fee"]:
        expect.true(run.schema[column] == pl.Float64, f"`{column}` is {run.schema[column]}; it should be Float64.")
