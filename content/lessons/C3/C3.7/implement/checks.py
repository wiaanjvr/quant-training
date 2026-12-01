import math

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

FUND = pd.read_csv("fundamentals.csv")
BS = pd.read_csv("balance_sheet.csv")
SEC = pd.read_csv("securities.csv")
PRICES = pd.read_csv("prices.csv")
COLUMNS = ["sector", "currency", "market_cap_m", "enterprise_value_m", "ev_ebitda", "pe", "pb"]
NUMERIC = COLUMNS[2:]


def reference(year, date):
    """Independent build by merging, row by row, rather than by index alignment."""
    rows = (
        FUND[FUND.fiscal_year == year]
        .merge(BS[BS.fiscal_year == year][["ticker", "cash_m"]], on="ticker", how="left")
        .merge(SEC[["ticker", "sector", "currency"]], on="ticker", how="left")
        .merge(PRICES[PRICES.date == date][["ticker", "close"]], on="ticker", how="left")
    )
    out = {}
    for r in rows.itertuples():
        cap = r.close * r.shares_m
        ev = cap + r.total_debt_m - r.cash_m
        out[r.ticker] = {
            "sector": r.sector, "currency": r.currency, "market_cap_m": cap, "enterprise_value_m": ev,
            "ev_ebitda": ev / r.ebitda_m if r.ebitda_m > 0 and r.sector != "Financials" else np.nan,
            "pe": cap / r.net_income_m if r.net_income_m > 0 else np.nan,
            "pb": cap / r.total_equity_m if r.total_equity_m > 0 else np.nan,
        }
    return pd.DataFrame.from_dict(out, orient="index")[COLUMNS].sort_index()


REF = reference(2025, "2026-10-30")


def build(s, year=2025, date="2026-10-30", shuffled=False):
    what = f'multiples_table(fundamentals, balance_sheet, securities, prices, {year}, "{date}")'
    tables = [FUND, BS, SEC, PRICES]
    if shuffled:
        tables = [t.sample(frac=1.0, random_state=20261201 + k) for k, t in enumerate(tables)]
        what = what.replace("multiples_table(", "multiples_table(<rows shuffled> ", 1)
    table = s.call("multiples_table", *tables, year, date)
    expect.is_type(table, pd.DataFrame, what=what)
    expect.true(list(table.columns) == COLUMNS,
                f"`{what}` should have exactly the columns {', '.join(COLUMNS)} in that order, but its columns are "
                f"{short(list(table.columns))}.")
    return table, what


def same_values(table, ref, what):
    expect.true(list(table.index) == list(ref.index),
                f"`{what}` should have one row per company, indexed by ticker in alphabetical order. Its index "
                f"begins {short(list(table.index)[:5])} and has {len(table)} rows; expected "
                f"{short(list(ref.index)[:5])} and {len(ref)} rows.")
    for column in NUMERIC:
        for ticker in ref.index:
            got, want = table.loc[ticker, column], ref.loc[ticker, column]
            if isinstance(want, float) and math.isnan(want):
                expect.true(pd.isna(got), f"`{what}.loc[\"{ticker}\", \"{column}\"]` should be NaN, but it is {short(got)}.")
            else:
                expect.close(got, float(want), rel=1e-9, what=f'{what}.loc["{ticker}", "{column}"]')


@check("One row per company, indexed by ticker in alphabetical order, with the seven columns", concept="val.relative_valuation",
       feedback="Index the table by ticker and sort it; build the columns in the order the brief lists them.")
def shape(s):
    table, what = build(s)
    expect.true(list(table.index) == list(REF.index),
                f"`{what}` should be indexed by the 60 tickers in alphabetical order; its index begins "
                f"{short(list(table.index)[:5])} and has {len(table)} rows.")


@check("Blackwater: market capitalisation, enterprise value and multiples", concept="val.relative_valuation",
       feedback="Market capitalisation is the close on 30 October 2026 times FY2025 `shares_m`. Enterprise value "
       "adds `total_debt_m` and takes off FY2025 `cash_m` from the balance sheet. If EV is out by about 104, the "
       "cash is missing; by about 440, the debt.")
def blackwater(s):
    table, what = build(s)
    expect.close(table.loc["BKL", "market_cap_m"], 82.56 * 23.4896, kind="money", what=f'{what}.loc["BKL", "market_cap_m"]')
    expect.close(table.loc["BKL", "enterprise_value_m"], 82.56 * 23.4896 + 440.67 - 104.36, kind="money",
                 what=f'{what}.loc["BKL", "enterprise_value_m"]')
    for column in ["ev_ebitda", "pe", "pb"]:
        expect.close(table.loc["BKL", column], float(REF.loc["BKL", column]), rel=1e-9, what=f'{what}.loc["BKL", "{column}"]')


@check("Loss-makers have no P/E", category="edge", concept="val.pe",
       feedback="A P/E is undefined, not small, when earnings are not positive. Divide, then keep the result only "
       "where net income is above zero: `.where(net_income > 0)` puts NaN everywhere else.")
def no_negative_pe(s):
    table, what = build(s)
    missing = sorted(table.index[table["pe"].isna()])
    expect.true(missing == ["ELB", "HLD", "HXR", "LDR", "SBT", "TRS"],
                f"In `{what}`, the companies without a P/E should be the six with a FY2025 loss "
                f"(ELB, HLD, HXR, LDR, SBT, TRS), but they are {short(missing)}.")


@check("Financials and negative-EBITDA companies have no EV/EBITDA", category="edge", concept="val.ev_ebitda",
       feedback="EV/EBITDA is NaN where EBITDA is not positive and for every company in the Financials sector, "
       "whose borrowing is part of the business and whose EBITDA in our statements is only a model figure.")
def no_bank_ev(s):
    table, what = build(s)
    missing = sorted(table.index[table["ev_ebitda"].isna()])
    expect.true(missing == ["ELB", "GRB", "HLD", "IRA", "KSC", "MMU", "PNF", "THB"],
                f"In `{what}`, the companies without an EV/EBITDA should be the six Financials and the two with "
                f"negative EBITDA (ELB, HLD), but they are {short(missing)}.")


@check("Every value agrees with an independent build, even when the tables' rows arrive in another order",
       category="numerical", concept="val.relative_valuation",
       feedback="Each company's figures must come from its own rows of the four tables for the same year, matched "
       "by ticker. Combining columns by position (`.values`, or tables that are not indexed by ticker) only works "
       "while every file happens to list the companies in the same order.")
def every_value(s):
    table, what = build(s, shuffled=True)
    same_values(table, REF, what)


@check("Another year and price date: FY2024 at the closes of 30 October 2025", concept="val.relative_valuation",
       feedback="Nothing about FY2025 or 30 October 2026 belongs inside the function: the year selects the "
       "fundamentals and the cash, and the date selects the closes.")
def another_year(s):
    table, what = build(s, 2024, "2025-10-30")
    same_values(table, reference(2024, "2025-10-30"), what)


@check("peer_summary: the broker's four peers on EV/EBITDA", concept="ds.robust_summaries",
       feedback="Count, mean and median of the peers' values in the column. The mean is pulled up by the "
       "software company at 21 times; the median is not.")
def broker(s):
    table = REF.copy()
    result = s.call("peer_summary", table, ["ASE", "CFA", "FLM", "VRC"], "ev_ebitda")
    what = 'peer_summary(table, ["ASE", "CFA", "FLM", "VRC"], "ev_ebitda")'
    expect.is_type(result, dict, what=what)
    expect.true(sorted(result) == ["count", "mean", "median"],
                f"`{what}` should return a dict with the keys count, mean and median, but its keys are {short(sorted(result))}.")
    values = [float(REF.loc[t, "ev_ebitda"]) for t in ["ASE", "CFA", "FLM", "VRC"]]
    expect.equal(result["count"], 4, what=what + '["count"]')
    expect.close(result["mean"], sum(values) / 4, rel=1e-9, what=what + '["mean"]')
    expect.close(result["median"], sum(sorted(values)[1:3]) / 2, rel=1e-9, what=what + '["median"]')


@check("peer_summary skips peers without a meaningful value", category="edge", concept="ds.robust_summaries",
       feedback="A NaN multiple is a company the multiple says nothing about. Drop it before counting and "
       "summarising, so that `count` tells the reader how many peers the median really rests on.")
def skips_nan(s):
    result = s.call("peer_summary", REF.copy(), ["ASE", "HLD", "FLM", "TRS"], "pe")
    values = sorted(float(REF.loc[t, "pe"]) for t in ["ASE", "FLM"])
    what = 'peer_summary(table, ["ASE", "HLD", "FLM", "TRS"], "pe")'
    expect.equal(result["count"], 2, what=what + '["count"]')
    expect.close(result["median"], sum(values) / 2, rel=1e-9, what=what + '["median"]')


@check("sector_medians: one row per sector, NaN skipped", concept="ds.pandas_groupby",
       feedback="Group the table by `sector` and take the median of the three multiple columns; pandas skips NaN "
       "within each group, so Financials end up with no EV/EBITDA median at all.")
def sectors(s):
    result = s.call("sector_medians", REF.copy())
    expect.is_type(result, pd.DataFrame, what="sector_medians(table)")
    sectors = sorted(REF["sector"].unique())
    expect.true(list(result.index) == sectors and list(result.columns) == ["ev_ebitda", "pe", "pb"],
                f"`sector_medians(table)` should be indexed by the {len(sectors)} sectors alphabetically with the columns "
                f"ev_ebitda, pe and pb, but it has index {short(list(result.index))} and columns {short(list(result.columns))}.")
    for sector in sectors:
        for column in ["ev_ebitda", "pe", "pb"]:
            values = sorted(v for v in REF.loc[REF["sector"] == sector, column] if not math.isnan(v))
            got = result.loc[sector, column]
            if not values:
                expect.true(pd.isna(got), f'`sector_medians(table).loc["{sector}", "{column}"]` should be NaN, but it is {short(got)}.')
                continue
            n = len(values)
            expected = values[n // 2] if n % 2 else (values[n // 2 - 1] + values[n // 2]) / 2
            expect.close(got, expected, rel=1e-9, what=f'sector_medians(table).loc["{sector}", "{column}"]')


@check("The input tables are not modified", category="quality", concept="ds.pandas_groupby",
       feedback="Filter and index into new objects. `set_index(..., inplace=True)` or adding a column to "
       "`fundamentals` changes the caller's table.")
def no_mutation(s):
    s.expect_no_mutation("multiples_table", FUND.copy(), BS.copy(), SEC.copy(), PRICES.copy(), 2025, "2026-10-30")
    s.expect_no_mutation("peer_summary", REF.copy(), ["ASE", "CFA"], "pe")
