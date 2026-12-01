import csv
import math
from pathlib import Path

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

COLUMNS = [
    "name", "sector", "currency", "price_date", "close", "market_cap_m",
    "pe", "pb", "ev_ebitda", "fcf_yield", "dividend_yield", "roe", "debt_to_equity",
]
TEXT = ["name", "sector", "currency"]
NUMERIC = COLUMNS[4:]
LOSS_MAKERS = ["ELB", "HLD", "HXR", "LDR", "SBT", "TRS"]
FINANCIALS = ["GRB", "IRA", "KSC", "MMU", "PNF", "THB"]
NEGATIVE_EBITDA = ["ELB", "HLD"]
NAN = float("nan")

STATEMENT_FIELDS = [
    "revenue_m", "ebitda_m", "net_income_m", "total_assets_m", "total_equity_m",
    "total_debt_m", "free_cash_flow_m", "shares_m", "dividend_per_share",
]


# ---- an independent reference: the csv module and plain arithmetic ------------------------------------


def missing(value):
    return value is None or (isinstance(value, float) and math.isnan(value))


def ratio(top, bottom):
    """top / bottom when both are known and the bottom is positive, otherwise NaN."""
    if missing(top) or missing(bottom) or bottom <= 0:
        return NAN
    return top / bottom


def reference(folder, fiscal_year=2025):
    """The expected universe as a dict of dicts, keyed by ticker."""
    folder = Path(folder)
    with open(folder / "securities.csv", encoding="utf-8", newline="") as handle:
        securities = list(csv.DictReader(handle))
    statements = {}
    with open(folder / "fundamentals.csv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if int(row["fiscal_year"]) == fiscal_year:
                statements[row["ticker"]] = {field: float(row[field]) for field in STATEMENT_FIELDS}
    latest = {}
    with open(folder / "prices.csv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["ticker"] not in latest or row["date"] > latest[row["ticker"]][0]:
                latest[row["ticker"]] = (row["date"], float(row["close"]))
    expected = {}
    for security in securities:
        ticker = security["ticker"]
        figures = statements.get(ticker, {field: NAN for field in STATEMENT_FIELDS})
        date, close = latest.get(ticker, (None, NAN))
        market_cap = NAN if missing(close) else close * figures["shares_m"]
        enterprise_value = market_cap + figures["total_debt_m"]
        expected[ticker] = {
            "name": security["name"],
            "sector": security["sector"],
            "currency": security["currency"],
            "price_date": None if date is None else pd.Timestamp(date),
            "close": close,
            "market_cap_m": market_cap,
            "pe": ratio(market_cap, figures["net_income_m"]),
            "pb": ratio(market_cap, figures["total_equity_m"]),
            "ev_ebitda": NAN if security["sector"] == "Financials" else ratio(enterprise_value, figures["ebitda_m"]),
            "fcf_yield": ratio(figures["free_cash_flow_m"], market_cap),
            "dividend_yield": ratio(figures["dividend_per_share"], close),
            "roe": ratio(figures["net_income_m"], figures["total_equity_m"]),
            "debt_to_equity": ratio(figures["total_debt_m"], figures["total_equity_m"]),
        }
    return expected


# ---- helpers -----------------------------------------------------------------------------------------


def universe_of(s, folder, what, **kwargs):
    """Call build_universe and check the shape of what comes back."""
    table = s.call("build_universe", folder, **kwargs)
    expect.true(
        isinstance(table, pd.DataFrame),
        f"`{what}` should return a DataFrame, but it returned {short(table)} ({type(table).__name__}).",
    )
    expect.true(
        table.index.name == "ticker",
        f"The index of `{what}` should be the tickers, named `ticker`; its name is {table.index.name!r}. "
        "`set_index(\"ticker\")` keeps the name.",
    )
    expect.true(
        list(table.columns) == COLUMNS,
        f"`{what}` should have exactly these columns, in this order: {COLUMNS}. It has {list(table.columns)}.",
    )
    return table


def show(value):
    """A cell as a learner would read it: 12.5, not np.float64(12.5)."""
    try:
        return repr(float(value))
    except (TypeError, ValueError):
        return repr(value)


def compare(table, expected, what, columns=COLUMNS, defined_only=False):
    """Every expected value, ticker by ticker and column by column, with a message naming the cell.

    defined_only  compare only the cells the reference defines, so that a check about something else does
                  not fail on the rules for undefined values (which have checks of their own)
    """
    found = list(table.index)
    expect.true(
        found == sorted(expected),
        f"`{what}` should have one row per security, sorted by ticker: {short(sorted(expected))}. "
        f"Its index is {short(found)}.",
    )
    for ticker, row in expected.items():
        for column in columns:
            actual = table.at[ticker, column]
            wanted = row[column]
            cell = f"{what}.loc[{ticker!r}, {column!r}]"
            if column in TEXT:
                expect.equal(actual, wanted, what=cell)
            elif column == "price_date":
                if wanted is None:
                    if not defined_only:
                        expect.true(pd.isna(actual), f"`{cell}` should be missing (NaT): there is no price, but it is {actual!r}.")
                else:
                    expect.true(
                        not pd.isna(actual) and pd.Timestamp(actual) == wanted,
                        f"`{cell}` should be {wanted.date()}, but it is {actual!r}.",
                    )
            elif missing(wanted):
                if not defined_only:
                    expect.true(
                        pd.isna(actual),
                        f"`{cell}` should be undefined (NaN), but it is {show(actual)}.",
                    )
            else:
                expect.true(not pd.isna(actual), f"`{cell}` should be {wanted!r}, but it is NaN.")
                expect.close(float(actual), wanted, tol=1e-9, rel=1e-9, what=cell)


def write_delivery(folder, securities, fundamentals, prices):
    """Write a small delivery of the three files into `folder`."""
    folder = Path(folder)
    folder.mkdir(exist_ok=True)
    pd.DataFrame(securities, columns=["ticker", "name", "sector", "currency", "listed", "beta"]).to_csv(
        folder / "securities.csv", index=False
    )
    pd.DataFrame(fundamentals, columns=["ticker", "fiscal_year", *STATEMENT_FIELDS]).to_csv(
        folder / "fundamentals.csv", index=False
    )
    pd.DataFrame(prices, columns=["date", "ticker", "close", "volume"]).to_csv(folder / "prices.csv", index=False)
    return str(folder)


def statement(ticker, year, *, ebitda, net_income, equity, debt, fcf, shares, dps):
    return [ticker, year, 1000.0, ebitda, net_income, equity + debt + 100.0, equity, debt, fcf, shares, dps]


UNDEFINED = (
    "A multiple with no meaning is NaN, never a number: a P/E needs positive earnings, P/B, ROE and "
    "debt-to-equity need positive equity, EV/EBITDA needs positive EBITDA and is undefined for Financials. "
    "`(top / bottom).where(bottom > 0)` keeps the ratio only where the denominator is positive; a plain "
    "division by zero gives an infinity, and a negative denominator gives a negative multiple that looks cheap."
)
LATEST = (
    "The latest close is each security's own: its price on the latest date for which it has one. Order "
    "the rows by date before you take the last one per ticker; a file's row order is not a promise."
)


# ---- checks ------------------------------------------------------------------------------------------


@check("build_universe(\".\") gives one row per security, indexed by ticker, with the thirteen columns", concept="ds.pandas_io")
def table_shape(s):
    table = universe_of(s, ".", 'build_universe(".")')
    expect.equal(len(table), 60, what='len(build_universe("."))')
    expect.true(table.index.is_unique, "Each ticker should appear once in the universe table.")
    expect.true(
        list(table.index) == sorted(table.index),
        "The rows should be sorted by ticker, A to Z. `sort_index()` sorts by the index.",
    )


@check(
    "Every value in the real universe matches the statements and the latest closes",
    category="numerical",
    concept="ds.pandas_merge",
    feedback="Compare the cell named above with its definition in the table and with the rules for undefined "
    "values. Each figure combines one FY2025 statement row with the security's own latest close, and "
    "market capitalisation is that close times `shares_m`.",
)
def real_values(s):
    table = universe_of(s, ".", 'build_universe(".")')
    compare(table, reference("."), "universe")


@check(
    "Loss-makers have no P/E, Financials and negative-EBITDA companies no EV/EBITDA, and nothing is infinite",
    category="edge",
    concept="ds.missing_data",
    feedback=UNDEFINED,
)
def undefined_multiples(s):
    table = universe_of(s, ".", 'build_universe(".")')
    numbers = table[NUMERIC].astype(float)
    infinite = [(t, c) for c in NUMERIC for t in table.index if np.isinf(numbers.at[t, c])]
    expect.true(not infinite, f"These cells are infinite: {short(infinite)}. An undefined multiple is NaN.")
    no_pe = sorted(table.index[table["pe"].isna()])
    expect.equal(no_pe, LOSS_MAKERS, what="the tickers whose P/E is NaN")
    no_ev = sorted(table.index[table["ev_ebitda"].isna()])
    expect.equal(no_ev, sorted(FINANCIALS + NEGATIVE_EBITDA), what="the tickers whose EV/EBITDA is NaN")
    for column in ["close", "market_cap_m", "pb", "fcf_yield", "dividend_yield", "roe", "debt_to_equity"]:
        gaps = sorted(table.index[table[column].isna()])
        expect.true(not gaps, f"`{column}` is defined for every company in the real data, but it is NaN for {short(gaps)}.")
    negative_pe = sorted(table.index[table["pe"] < 0])
    expect.true(not negative_pe, f"These companies have a negative P/E: {short(negative_pe)}. A loss has no P/E.")


@check(
    "Dates are dates and figures are floats",
    category="quality",
    concept="ds.pandas_io",
    feedback="`pd.read_csv` reads a date column as text unless you ask: `parse_dates=[\"date\"]`. A date held "
    "as text cannot be compared reliably, and nothing downstream can tell it is a date.",
)
def dtypes(s):
    table = universe_of(s, ".", 'build_universe(".")')
    expect.true(
        pd.api.types.is_datetime64_any_dtype(table["price_date"]),
        f"`universe[\"price_date\"]` should hold dates (datetime64), but its dtype is {table['price_date'].dtype}.",
    )
    for column in NUMERIC:
        expect.true(
            table[column].dtype == np.float64,
            f"`universe[{column!r}]` should be float64, but its dtype is {table[column].dtype}.",
        )


@check(
    "fiscal_year chooses the statements: FY2024 figures with the same latest closes",
    concept="ds.pandas_filtering",
    feedback="Filter the statements to the year asked for before combining them with anything. Without the "
    "filter, each ticker has five statement rows and the join multiplies the universe.",
)
def other_year(s):
    table = universe_of(s, ".", 'build_universe(".", fiscal_year=2024)', fiscal_year=2024)
    compare(table, reference(".", 2024), "universe_2024", defined_only=True)


@check(
    "It reads whatever folder it is given, whatever order the price rows arrive in",
    category="edge",
    concept="ds.pandas_sorting",
    feedback=LATEST + " And read the three files from `folder`, not from the workspace.",
)
def small_delivery(s):
    securities = [
        ["ARC", "Arcadia Foods", "Consumer Staples", "USD", "2001-04-02", 0.7],
        ["BRK", "Brookfield Rail", "Industrials", "GBP", "1998-09-14", 1.1],
        ["CLV", "Clovelly Bank", "Financials", "EUR", "1987-03-01", 1.2],
    ]
    fundamentals = [
        statement("ARC", 2025, ebitda=80.0, net_income=40.0, equity=200.0, debt=50.0, fcf=30.0, shares=10.0, dps=1.5),
        statement("BRK", 2025, ebitda=150.0, net_income=60.0, equity=300.0, debt=240.0, fcf=-12.0, shares=50.0, dps=0.2),
        statement("CLV", 2025, ebitda=90.0, net_income=45.0, equity=500.0, debt=900.0, fcf=40.0, shares=20.0, dps=1.0),
    ]
    prices = [
        ["2026-10-30", "BRK", 12.5, 1000],
        ["2026-10-28", "ARC", 51.0, 1000],
        ["2026-10-30", "CLV", 24.0, 1000],
        ["2026-10-30", "ARC", 52.0, 1000],
        ["2026-10-29", "BRK", 12.0, 1000],
        ["2026-10-28", "CLV", 25.0, 1000],
        ["2026-10-29", "ARC", 50.0, 1000],
        ["2026-10-28", "BRK", 11.5, 1000],
        ["2026-10-29", "CLV", 23.0, 1000],
    ]
    folder = write_delivery("check_small", securities, fundamentals, prices)
    table = universe_of(s, folder, 'build_universe("check_small")')
    compare(table, reference(folder), "universe", columns=["price_date", "close", "market_cap_m"])


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_groupby",
    feedback="A hidden delivery includes a share that was suspended: its prices stop days before everyone "
    "else's. Its latest close is still its own last price, dated when it was struck, not a missing value "
    "and not another company's price. " + LATEST,
)
def suspended_share(s):
    securities = [
        ["DUN", "Dunmore Mills", "Materials", "GBP", "1990-01-02", 0.9],
        ["EVE", "Evesham Water", "Utilities", "GBP", "1995-06-30", 0.4],
    ]
    fundamentals = [
        statement("DUN", 2025, ebitda=60.0, net_income=20.0, equity=150.0, debt=90.0, fcf=15.0, shares=30.0, dps=0.4),
        statement("EVE", 2025, ebitda=110.0, net_income=35.0, equity=400.0, debt=700.0, fcf=25.0, shares=80.0, dps=0.3),
    ]
    prices = [
        ["2026-10-30", "EVE", 6.10, 1000],
        ["2026-10-20", "DUN", 4.40, 1000],
        ["2026-10-29", "EVE", 6.05, 1000],
        ["2026-10-19", "DUN", 4.55, 1000],
        ["2026-10-28", "EVE", 6.00, 1000],
        ["2026-10-21", "DUN", 4.20, 1000],
    ]
    folder = write_delivery("check_suspended", securities, fundamentals, prices)
    table = universe_of(s, folder, "build_universe(...)")
    compare(table, reference(folder), "universe")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_merge",
    feedback="A hidden delivery includes a security with statements for other years but not this one, a "
    "security with no prices at all, and statements and prices for a ticker that is not a security. The "
    "universe is the securities file: every security exactly once, keeping what is known about it and "
    "NaN for the rest, and nothing that is not a security. An inner join drops the first two; joining "
    "from the statements adds the third.",
)
def nothing_dropped(s):
    securities = [
        ["FAL", "Falmouth Leisure", "Consumer Discretionary", "GBP", "2004-05-05", 1.3],
        ["GOR", "Gorran Software", "Technology", "USD", "2015-11-11", 1.2],
        ["HAY", "Haytor Mining", "Materials", "ZAR", "1999-02-26", 1.0],
    ]
    fundamentals = [
        statement("FAL", 2024, ebitda=70.0, net_income=20.0, equity=180.0, debt=60.0, fcf=10.0, shares=25.0, dps=0.5),
        statement("FAL", 2025, ebitda=75.0, net_income=22.0, equity=190.0, debt=55.0, fcf=12.0, shares=25.0, dps=0.5),
        statement("GOR", 2024, ebitda=40.0, net_income=18.0, equity=90.0, debt=0.0, fcf=16.0, shares=12.0, dps=0.0),
        statement("HAY", 2025, ebitda=300.0, net_income=120.0, equity=900.0, debt=400.0, fcf=90.0, shares=60.0, dps=2.0),
        statement("ZZZ", 2025, ebitda=10.0, net_income=5.0, equity=50.0, debt=5.0, fcf=4.0, shares=5.0, dps=0.1),
    ]
    prices = [
        ["2026-10-29", "FAL", 9.80, 1000],
        ["2026-10-30", "FAL", 9.90, 1000],
        ["2026-10-29", "GOR", 31.00, 1000],
        ["2026-10-30", "GOR", 31.50, 1000],
        ["2026-10-30", "ZZZ", 3.00, 1000],
    ]
    folder = write_delivery("check_gaps", securities, fundamentals, prices)
    table = universe_of(s, folder, "build_universe(...)")
    compare(table, reference(folder), "universe")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.missing_data",
    feedback="A hidden delivery has a company that broke even exactly, one with negative equity, one with "
    "EBITDA of zero, a bank with healthy EBITDA, a negative free cash flow and a company that paid no "
    "dividend. " + UNDEFINED + " A negative free cash flow is a real, negative yield, and no dividend is a "
    "yield of 0.0: both are defined.",
)
def zero_and_negative(s):
    securities = [
        ["IVY", "Ivybridge Hotels", "Consumer Discretionary", "EUR", "2008-08-08", 1.4],
        ["JUR", "Jurassic Coast Ferries", "Industrials", "GBP", "1979-07-01", 1.1],
        ["KYN", "Kynance Biotech", "Healthcare", "USD", "2019-03-15", 1.6],
        ["LAN", "Lanyon Building Society", "Financials", "GBP", "1923-01-01", 0.8],
    ]
    fundamentals = [
        statement("IVY", 2025, ebitda=50.0, net_income=0.0, equity=120.0, debt=80.0, fcf=-6.0, shares=40.0, dps=0.0),
        statement("JUR", 2025, ebitda=30.0, net_income=-15.0, equity=-20.0, debt=260.0, fcf=4.0, shares=15.0, dps=0.0),
        statement("KYN", 2025, ebitda=0.0, net_income=-40.0, equity=300.0, debt=10.0, fcf=-55.0, shares=90.0, dps=0.0),
        statement("LAN", 2025, ebitda=95.0, net_income=48.0, equity=600.0, debt=1500.0, fcf=30.0, shares=100.0, dps=0.9),
    ]
    prices = [
        ["2026-10-30", "IVY", 14.0, 1000],
        ["2026-10-30", "JUR", 2.4, 1000],
        ["2026-10-30", "KYN", 7.5, 1000],
        ["2026-10-30", "LAN", 6.2, 1000],
    ]
    folder = write_delivery("check_edges", securities, fundamentals, prices)
    table = universe_of(s, folder, "build_universe(...)")
    numbers = table[NUMERIC].astype(float)
    expect.true(not np.isinf(numbers.to_numpy()).any(), "The table contains an infinity.")
    compare(table, reference(folder), "universe")
