import csv

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect

STATEMENT = "custodian_positions_2026-10-31.csv"
COLUMNS = ["account", "ticker", "name", "currency", "quantity", "average_cost", "price", "market_value", "price_date"]
UNPRICED = {("ACC0001", "HXR"): 68.92, ("ACC0008", "CGP"): 42.32, ("ACC0016", "FEL"): 83.91, ("ACC0069", "DNP"): 134.35}

SMALL_STATEMENT = """Vale & Harrow Private Wealth - custodian position statement
Positions as at close of business 03/11/2026; report generated 04/11/2026 06:15
Account,Ticker,Security Name,Currency,Quantity,Average Cost,Price,Market Value,Price Date
ACC0101,ALD,Aldermoor Systems,USD,"1,200",50.1000,66.43,79716.00,03/11/2026
ACC0101,bws ,Brightwater Software,GBP,"15,000",9.2000,n/a,n/a,03/11/2026
ACC0102,QLN,Quillon Networks,USD,150,90.0000,113.90,17085.00,03/11/2026
TOTAL,,,,"16,350",,,,
"""

_CACHE = {}


def reference_positions():
    """The clean statement, built with the csv module rather than with read_csv."""
    if "positions" not in _CACHE:
        with open(STATEMENT, encoding="utf-8", newline="") as handle:
            lines = handle.read().splitlines()[2:]
        records, seen = [], set()
        for row in csv.DictReader(lines):
            if row["Account"] == "TOTAL":
                continue
            record = (
                row["Account"],
                row["Ticker"].strip().upper(),
                row["Security Name"],
                row["Currency"],
                int(row["Quantity"].replace(",", "")),
                float(row["Average Cost"]),
                float("nan") if row["Price"] == "n/a" else float(row["Price"]),
                float("nan") if row["Market Value"] == "n/a" else float(row["Market Value"]),
                pd.Timestamp(int(row["Price Date"][6:]), int(row["Price Date"][3:5]), int(row["Price Date"][:2])),
            )
            key = tuple("nan" if isinstance(v, float) and v != v else v for v in record)
            if key not in seen:
                seen.add(key)
                records.append(record)
        _CACHE["positions"] = pd.DataFrame(records, columns=COLUMNS)
    return _CACHE["positions"].copy()


def reference_closes():
    if "closes" not in _CACHE:
        prices = pd.read_csv("prices.csv")
        _CACHE["closes"] = prices[prices["date"] == "2026-10-30"].set_index("ticker")["close"]
    return _CACHE["closes"].copy()


def reference_filled():
    positions = reference_positions()
    missing = positions["price"].isna()
    positions.loc[missing, "price"] = positions.loc[missing, "ticker"].map(reference_closes())
    positions.loc[missing, "market_value"] = positions.loc[missing, "quantity"] * positions.loc[missing, "price"]
    positions["price_source"] = np.where(missing, "firm", "custodian")
    return positions


def loaded(s, path=STATEMENT):
    what = f'load_positions("{path}")'
    result = s.call("load_positions", path)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`{what}` should return a tuple `(positions, control_total)`, but it returned a {type(result).__name__}.")
    positions, total = result
    if not isinstance(positions, pd.DataFrame):
        raise CheckFailed(f"The first item `{what}` returns should be a DataFrame, but it is a {type(positions).__name__}.")
    absent = [name for name in COLUMNS if name not in positions.columns]
    if absent:
        raise CheckFailed(
            f"`{what}[0]` has no column called {absent[0]!r}. Its columns are {list(positions.columns)}; rename "
            f"them to {COLUMNS}."
        )
    return positions, total, what


def row_of(frame, account, ticker, what):
    rows = frame[(frame["account"] == account) & (frame["ticker"] == ticker)]
    if len(rows) != 1:
        raise CheckFailed(f"`{what}` should have exactly one row for {account} {ticker}; it has {len(rows)}.")
    return rows.iloc[0]


def close(actual, expected, what, rel=1e-9):
    try:
        actual = float(actual)
    except (TypeError, ValueError):
        pass
    expect.close(actual, expected, rel=rel, what=what)


@check(
    "load_positions: 607 positions in nine clean columns, and the control total",
    concept="ds.data_cleaning",
    feedback="The header is on the third line (`skiprows=2`). The TOTAL line is a footer, not a position: "
    "take its quantity, then remove it with a boolean mask on `Account`. Three positions appear twice, "
    "identical in every column; `drop_duplicates()` removes the second copies. A position with no price "
    "is still a position: it stays in the table.",
)
def loads(s):
    positions, total, what = loaded(s)
    expect.equal(list(positions.columns), COLUMNS, what=f"list({what}[0].columns)")
    expect.equal(len(positions), 607, what=f"len({what}[0])")
    expect.true(
        isinstance(total, (int, np.integer)) and not isinstance(total, bool),
        f"The control total should be an int, but `{what}[1]` is {total!r} ({type(total).__name__}).",
    )
    expect.equal(int(total), 19_002_059, what=f"{what}[1]")
    expect.true(
        list(positions.index) == list(range(len(positions))),
        f"`{what}[0]` should have a fresh index 0, 1, 2, ... after rows were removed. Use `reset_index(drop=True)`.",
    )


@check(
    "Quantities are integers, prices are numbers, and dates are dates",
    concept="ds.pandas_io",
    feedback="`thousands=\",\"` lets `read_csv` read \"109,200\" as the number 109200. A date written "
    "day/month/year needs `pd.to_datetime(..., format=\"%d/%m/%Y\")`; without a format pandas reads "
    "03/11/2026 as the 11th of March.",
)
def types(s):
    positions, _, what = loaded(s)
    expect.true(
        pd.api.types.is_integer_dtype(positions["quantity"]),
        f"`{what}[0][\"quantity\"]` should hold integers, but its dtype is {positions['quantity'].dtype}.",
    )
    expect.true(
        pd.api.types.is_float_dtype(positions["price"]),
        f"`{what}[0][\"price\"]` should hold numbers (float), but its dtype is {positions['price'].dtype}.",
    )
    expect.true(
        pd.api.types.is_datetime64_any_dtype(positions["price_date"]),
        f"`{what}[0][\"price_date\"]` should hold dates, but its dtype is {positions['price_date'].dtype}.",
    )
    dates = set(positions["price_date"].dt.strftime("%Y-%m-%d"))
    expect.equal(dates, {"2026-10-30"}, what=f"set of {what}[0][\"price_date\"]")
    expect.equal(int(positions["quantity"].sum()), 19_002_059, what=f'{what}[0]["quantity"].sum()')


@check(
    "Tickers are stripped and in capitals, and each duplicate is kept once",
    concept="py.string_methods",
    feedback="`\" YRP\"`, `\"YRP \"` and `\"yrp\"` are three different strings and one company. "
    "`.str.strip().str.upper()` cleans the whole column at once. Clean before you remove duplicates, so "
    "that two copies of a row that differ only in spacing are recognised as the same row.",
)
def tickers(s):
    positions, _, what = loaded(s)
    bad = sorted({t for t in positions["ticker"] if not (isinstance(t, str) and t.isalpha() and t.isupper() and t == t.strip())})
    expect.true(not bad, f"`{what}[0]` still has tickers that are not clean capitals: {bad[:4]}.")
    expect.equal(row_of(positions, "ACC0034", "BMH", what)["ticker"], "BMH", what="the ticker of ACC0034's Beaumont Hotels row")
    row_of(positions, "ACC0063", "MMU", what)
    row_of(positions, "ACC0002", "FEL", what)
    row_of(positions, "ACC0006", "DNP", what)
    expect.true(
        not positions.duplicated(["account", "ticker"]).any(),
        f"`{what}[0]` still has an account holding the same ticker on two rows.",
    )


@check(
    "The four positions priced n/a are still missing, not zero",
    category="edge",
    concept="ds.missing_data",
    feedback="A price of 0.0 says the shares are worthless; NaN says nobody told you the price. They are "
    "different statements, and only one is true here. Do not fill or zero the missing prices while "
    "loading: that decision belongs to `fill_prices`, where it is recorded.",
)
def still_missing(s):
    positions, _, what = loaded(s)
    missing = positions[positions["price"].isna()]
    expect.equal(
        sorted(zip(missing["account"], missing["ticker"])),
        sorted(UNPRICED),
        what=f"the (account, ticker) pairs with no price in {what}[0]",
    )
    expect.equal(int(positions["market_value"].isna().sum()), 4, what=f'{what}[0]["market_value"].isna().sum()')
    expect.equal(int((positions["price"] == 0).sum()), 0, what=f'({what}[0]["price"] == 0).sum()')


@check(
    "A statement dated 03/11/2026 is read as 3 November, not 11 March",
    category="edge",
    concept="ds.data_cleaning",
    feedback="Every date in this month's statement is 30/10/2026, which cannot be misread because there is "
    "no thirtieth month. Next month's will not be so kind. Give `pd.to_datetime` the format "
    "\"%d/%m/%Y\" so that day and month can never swap.",
)
def ambiguous_dates(s):
    with open("statement_2026-11-04.csv", "w", encoding="utf-8", newline="") as handle:
        handle.write(SMALL_STATEMENT)
    positions, total, what = loaded(s, "statement_2026-11-04.csv")
    expect.equal(len(positions), 3, what=f"len({what}[0])")
    expect.equal(int(total), 16_350, what=f"{what}[1]")
    dates = sorted(set(pd.to_datetime(positions["price_date"]).dt.strftime("%Y-%m-%d")))
    expect.equal(dates, ["2026-11-03"], what=f'the dates in {what}[0]["price_date"]')
    expect.true(
        "BWS" in set(positions["ticker"]) and int(positions["price"].isna().sum()) == 1,
        f"In `{what}`, the second row's ticker should be cleaned to BWS and its price left missing.",
    )


@check(
    "firm_closes: the firm's closes on one date, indexed by ticker",
    concept="ds.pandas_filtering",
    feedback="Keep the rows whose date is the one asked for (a boolean mask), then make the ticker the "
    "index and keep the close: `set_index(\"ticker\")[\"close\"]`. The dates in `prices` may be text.",
)
def closes_on_date(s):
    what = 'firm_closes(prices, "2026-10-30")'
    closes = s.call("firm_closes", pd.read_csv("prices.csv"), "2026-10-30")
    if not isinstance(closes, pd.Series):
        raise CheckFailed(f"`{what}` should return a Series indexed by ticker, but it returned a {type(closes).__name__}.")
    expect.equal(len(closes), 60, what=f"len({what})")
    for ticker, value in [("HXR", 68.92), ("DNP", 134.35), ("ALD", 66.43)]:
        if ticker not in closes.index:
            raise CheckFailed(f"`{what}` has no entry for {ticker}. Is the Series indexed by ticker?")
        close(closes[ticker], value, what=f'{what}["{ticker}"]')


@check(
    "fill_prices: the four missing prices come from the firm, with their market values and a source",
    concept="ds.imputation",
    feedback="Record which prices are missing before filling anything: afterwards the evidence is gone. "
    "Fill from `positions[\"ticker\"].map(closes)`, recompute `market_value` on the filled rows only, and "
    "mark those rows \"firm\" in `price_source`; every other row keeps the custodian's figures.",
)
def fills(s):
    what = "fill_prices(positions, closes)"
    filled = s.call("fill_prices", reference_positions(), reference_closes())
    if not isinstance(filled, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned a {type(filled).__name__}.")
    expect.true(
        list(filled.columns) == COLUMNS + ["price_source"],
        f"`{what}` should keep the nine columns of `positions`, in order, and add `price_source` as the last "
        f"column. Its columns are {list(filled.columns)}.",
    )
    expect.equal(len(filled), 607, what=f"len({what})")
    counts = filled["price_source"].value_counts().to_dict()
    expect.equal({k: int(v) for k, v in counts.items()}, {"custodian": 603, "firm": 4}, what=f'{what}["price_source"].value_counts()')
    for (account, ticker), price in UNPRICED.items():
        row = row_of(filled, account, ticker, what)
        close(row["price"], price, what=f"the price of {account} {ticker}")
        close(row["market_value"], row["quantity"] * price, what=f"the market value of {account} {ticker}")
        expect.equal(row["price_source"], "firm", what=f"the price_source of {account} {ticker}")
    untouched = row_of(filled, "ACC0001", "ASE", what)
    close(untouched["market_value"], 1_929_564.00, what="the market value of ACC0001 ASE (priced by the custodian)")


@check(
    "fill_prices leaves a price missing when the firm has none either, and does not change its input",
    category="edge",
    concept="ds.imputation",
    feedback="A fill can only use a value that exists. When the firm has no close for a ticker, `map` gives "
    "NaN, the price stays missing, and `price_source` should say \"missing\" so the gap is visible. Work on "
    "`positions.copy()` so the caller's table is untouched.",
)
def no_source(s):
    positions = reference_positions()
    before = positions.copy(deep=True)
    closes = reference_closes().drop(["DNP"])
    try:
        filled = s.fn("fill_prices")(positions, closes)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`fill_prices(positions, closes)` raised {type(error).__name__}: {error}") from None
    expect.true(
        positions.equals(before) and list(positions.columns) == list(before.columns),
        "`fill_prices` changed the `positions` table it was given. Build the result on a copy.",
    )
    if not isinstance(filled, pd.DataFrame):
        raise CheckFailed("`fill_prices(positions, closes)` should return a DataFrame.")
    row = row_of(filled, "ACC0069", "DNP", "fill_prices(positions, closes without DNP)")
    expect.true(
        pd.isna(row["price"]) and pd.isna(row["market_value"]) and row.get("price_source") == "missing",
        "With no firm close for DNP, ACC0069's DNP row should keep a missing price and market value and have "
        f"`price_source` \"missing\"; it has price {float(row['price'])!r} and source {row.get('price_source')!r}.",
    )


def expect_contract_breach(s, frame, total, rule):
    try:
        s.fn("check_positions")(frame, total)
    except AssertionError as error:
        expect.true(
            str(error).strip() != "",
            f"`check_positions` raised AssertionError for {rule}, but with no message. Write "
            "`assert condition, \"what is wrong\"` so that the person reading the log knows which rule broke.",
        )
        return
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(
            f"For {rule}, `check_positions` raised {type(error).__name__}: {error}. The contract should fail "
            "with an AssertionError from an `assert` statement."
        ) from None
    raise CheckFailed(f"`check_positions` accepted a statement with {rule}. It should fail with AssertionError.")


@check(
    "check_positions accepts the clean statement and stops each broken one with a message",
    concept="se.assertions",
    feedback="One `assert` per rule, each reduced to a single True or False: `not frame.duplicated([...]).any()`, "
    "`frame[\"quantity\"].sum() == control_total`, `(frame[\"quantity\"] > 0).all()`, "
    "`frame[\"ticker\"].str.fullmatch(\"[A-Z]{3,4}\").all()`, `frame[\"price\"].notna().all()`. A Series "
    "after `assert` raises \"truth value is ambiguous\": reduce it first.",
)
def contract(s):
    clean = reference_filled()
    total = int(clean["quantity"].sum())
    try:
        result = s.fn("check_positions")(clean.copy(), total)
    except AssertionError as error:
        raise CheckFailed(f"`check_positions` rejected the clean, filled statement: {error}") from None
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`check_positions` raised {type(error).__name__} on the clean statement: {error}") from None
    expect.true(result is None, "`check_positions` should return nothing when the statement is sound.")

    duplicated = pd.concat([clean, clean.iloc[[10]]], ignore_index=True)
    expect_contract_breach(s, duplicated, total + int(clean["quantity"].iloc[10]), "an account holding a ticker twice")
    expect_contract_breach(s, clean.copy(), total + 1, "quantities that do not match the control total")
    zero = clean.copy()
    zero.loc[5, "quantity"] = 0
    expect_contract_breach(s, zero, total - int(clean["quantity"].iloc[5]), "a quantity of zero")
    lower = clean.copy()
    lower.loc[20, "ticker"] = "bmh"
    expect_contract_breach(s, lower, total, "a ticker in lower case")
    unpriced = clean.copy()
    unpriced.loc[3, "price"] = np.nan
    expect_contract_breach(s, unpriced, total, "a position with no price")
