import copy
import json

import pandas as pd

from qcheck import check, expect, short

TABLE = pd.read_csv("balance_sheet.csv")
with open("bkl_notes_fy2025.json", encoding="utf-8") as handle:
    BKL = json.load(handle)

PRICE = 82.56
# Blackwater FY2025, read from the statements by hand: debt 64.45 + 376.22, cash 104.36, 23.4896m shares.
BKL_CLAIMS = 64.45 + 376.22 - 104.36 + 31.80 + 6.40 - 18.50  # 356.01
BKL_SHARES = 23.4896 + 0.60 * (1 - 48.0 / PRICE) + 0.35 * (1 - 76.0 / PRICE)  # the 95.00 tranche is out

KEYS = ["diluted_shares", "equity_value", "value_per_share"]


def reference(ticker, ev, table, notes, price):
    """Independent bridge, used for the cases built inside the checks."""
    row = table[(table.ticker == ticker) & (table.fiscal_year == notes["fiscal_year"])].iloc[0]
    claims = (row.short_term_debt_m + row.long_term_debt_m - row.cash_m + notes["lease_liabilities_m"]
              + notes["non_controlling_interests_m"] - notes["associates_m"])
    shares = row.shares_year_end_m + sum(o["number"] * (1 - o["strike"] / price) for o in notes["options"] if o["strike"] < price)
    return float(ev - claims), float(shares)


def result_of(s, *args, what):
    result = s.call("share_value", *args)
    expect.is_type(result, dict, what=what)
    expect.true(sorted(result) == KEYS,
                f"`{what}` should return a dict with exactly the keys equity_value, diluted_shares and "
                f"value_per_share, but its keys are {short(sorted(result))}.")
    return result


def dvr_notes():
    return {"ticker": "DVR", "fiscal_year": 2025, "lease_liabilities_m": 12.6, "non_controlling_interests_m": 0.0,
            "associates_m": 3.1, "options": [{"number": 0.05, "strike": 60.0}]}


@check("share_value: Blackwater's equity value is the enterprise value less ZAR 356.01m", concept="val.ev_bridge",
       feedback="Take the FY2025 row for BKL. Borrowings are short-term plus long-term debt; cash comes off "
       "them; the notes add leases and the minority partner and take off the associate. If you are out by "
       "64.45, the short-term debt is missing; by 31.80, the leases.")
def bkl_equity(s):
    what = 'share_value("BKL", 2000.0, balance_sheet, notes, 82.56)'
    result = result_of(s, "BKL", 2000.0, TABLE, BKL, PRICE, what=what)
    expect.close(result["equity_value"], 2000.0 - BKL_CLAIMS, kind="money", what=what + '["equity_value"]')


@check("share_value: two of Blackwater's three tranches are in the money at 82.56", concept="val.dilution",
       feedback="Start from `shares_year_end_m`, the shares in issue at the year end, and add "
       "`number * (1 - strike / price)` for each tranche struck below the price. The tranche at 95.00 is out "
       "of the money.")
def bkl_shares(s):
    what = 'share_value("BKL", 2000.0, balance_sheet, notes, 82.56)'
    result = result_of(s, "BKL", 2000.0, TABLE, BKL, PRICE, what=what)
    expect.close(result["diluted_shares"], BKL_SHARES, rel=1e-9, what=what + '["diluted_shares"]')
    expect.close(result["value_per_share"], (2000.0 - BKL_CLAIMS) / BKL_SHARES, rel=1e-9, what=what + '["value_per_share"]')


@check("market_implied_ev: the price of 82.56 implies an enterprise value of about ZAR 2,318m", concept="val.ev_bridge",
       feedback="Run the bridge backwards. The market is paying the price for every diluted share, so the "
       "equity it implies is price times diluted shares; add back every claim the bridge subtracted and take "
       "off every asset it added.")
def bkl_implied(s):
    actual = s.call("market_implied_ev", "BKL", TABLE, BKL, PRICE)
    expect.close(actual, PRICE * BKL_SHARES + BKL_CLAIMS, kind="money", what='market_implied_ev("BKL", balance_sheet, notes, 82.56)')


@check("At the market-implied enterprise value, the value per share is the price", category="numerical",
       concept="val.ev_bridge",
       feedback="`market_implied_ev` must be the exact inverse of `share_value` at the same price. If this "
       "fails while Blackwater's figures pass, the two functions treat an item differently.")
def round_trip(s):
    for price in [82.56, 50.0, 120.0]:
        ev = s.call("market_implied_ev", "BKL", TABLE, BKL, price)
        result = result_of(s, "BKL", ev, TABLE, BKL, price, what=f'share_value("BKL", {ev:.2f}, balance_sheet, notes, {price})')
        expect.close(result["value_per_share"], price, rel=1e-9,
                     what=f'share_value("BKL", market_implied_ev("BKL", ..., {price}), ..., {price})["value_per_share"]')


@check("share_value uses the balance sheet of the notes' fiscal year", concept="fin.balance_sheet",
       feedback="Select the row by ticker and by `notes[\"fiscal_year\"]`. A bridge built from last year's "
       "debt and cash, or from the last row in the file, is a different company.")
def follows_the_year(s):
    notes = copy.deepcopy(BKL)
    notes["fiscal_year"] = 2023
    equity, shares = reference("BKL", 1900.0, TABLE, notes, 70.0)
    result = result_of(s, "BKL", 1900.0, TABLE, notes, 70.0, what='share_value("BKL", 1900.0, balance_sheet, notes_for_fy2023, 70.0)')
    expect.close(result["equity_value"], equity, kind="money", what='share_value("BKL", 1900.0, ..., notes_for_fy2023, 70.0)["equity_value"]')
    expect.close(result["diluted_shares"], shares, rel=1e-9, what='share_value("BKL", 1900.0, ..., notes_for_fy2023, 70.0)["diluted_shares"]')


@check("share_value works for another company", concept="val.dilution",
       feedback="Nothing about Blackwater may be written into the function: the ticker, the year, the "
       "options and the notes items all come from the arguments.")
def another_company(s):
    notes = dvr_notes()
    equity, shares = reference("DVR", 650.0, TABLE, notes, 73.61)
    result = result_of(s, "DVR", 650.0, TABLE, notes, 73.61, what='share_value("DVR", 650.0, balance_sheet, dvr_notes, 73.61)')
    expect.close(result["equity_value"], equity, kind="money", what='share_value("DVR", ...)["equity_value"]')
    expect.close(result["value_per_share"], equity / shares, rel=1e-9, what='share_value("DVR", ...)["value_per_share"]')


@check("Below every strike, the options do not dilute", category="edge", concept="val.dilution")
def all_out(s):
    result = result_of(s, "BKL", 1500.0, TABLE, BKL, 40.0, what='share_value("BKL", 1500.0, balance_sheet, notes, 40.0)')
    expect.close(result["diluted_shares"], 23.4896, rel=1e-9, what='share_value("BKL", 1500.0, ..., 40.0)["diluted_shares"]')


@check("Notes for another company raise ValueError", category="edge", concept="val.ev_bridge",
       feedback="Compare the notes' ticker with the ticker asked for before using anything in them, and "
       "raise `ValueError` when they differ.")
def wrong_notes(s):
    expect.raises(ValueError, s.fn("share_value"), "DVR", 650.0, TABLE, copy.deepcopy(BKL), 73.61,
                  what='share_value("DVR", 650.0, balance_sheet, bkl_notes, 73.61)')


@check("A company and year the table does not hold raise ValueError", category="edge", concept="fin.balance_sheet",
       feedback="An empty selection is not an error by itself in pandas; `.iloc[0]` on it raises IndexError, "
       "and a sum over it quietly gives zero. Check that a row was found and raise `ValueError` if not.")
def missing_year(s):
    notes = copy.deepcopy(BKL)
    notes["fiscal_year"] = 2026
    expect.raises(ValueError, s.fn("share_value"), "BKL", 2000.0, TABLE, notes, PRICE,
                  what='share_value("BKL", 2000.0, balance_sheet, notes_for_fy2026, 82.56)')


@check("The table and the notes are not modified", category="quality", concept="val.ev_bridge",
       feedback="Filter into a new object instead of changing `balance_sheet` in place (no `inplace=True`, no "
       "new columns), and read the notes without popping or overwriting keys.")
def no_mutation(s):
    table, notes = TABLE.copy(), copy.deepcopy(BKL)
    s.expect_no_mutation("share_value", "BKL", 2000.0, table, notes, PRICE)
    s.expect_no_mutation("market_implied_ev", "BKL", table, notes, PRICE)
