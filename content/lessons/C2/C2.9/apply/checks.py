import math

import pandas as pd
from qcheck import CheckFailed, check, expect, short

COLUMNS = ["revenue_m", "net_income_m", "cash_from_operations_m", "capital_expenditure_m", "dividends_paid_m",
           "debt_repaid_m", "cash_m", "receivables_m", "inventory_m", "ppe_m", "payables_m", "debt_m", "equity_m",
           "balance_check"]
OPENING = {"revenue_m": 400.0, "cash_m": 35.0, "receivables_m": 55.0, "inventory_m": 40.0, "ppe_m": 220.0,
           "payables_m": 30.0, "debt_m": 120.0, "equity_m": 200.0}
DRIVERS = {"gross_margin": 0.40, "opex_ratio": 0.22, "capex_ratio": 0.06, "depreciation_rate": 0.10,
           "dso": 50.0, "dio": 60.0, "dpo": 45.0, "interest_rate": 0.05, "tax_rate": 0.25,
           "payout_ratio": 0.40, "debt_repayment_m": 20.0}


def model(opening, drivers, growth, fault=None):
    """An independent reference, written as balance-sheet deltas. `fault` breaks one link on purpose."""
    o = dict(opening)
    out = []
    for g in growth:
        rev = o["revenue_m"] * (1 + g)
        cogs = rev * (1 - drivers["gross_margin"])
        da = drivers["depreciation_rate"] * o["ppe_m"]
        pbt = rev - cogs - rev * drivers["opex_ratio"] - da - drivers["interest_rate"] * o["debt_m"]
        ni = pbt * (1 - drivers["tax_rate"]) if pbt > 0 else pbt
        rec, inv, pay = rev * drivers["dso"] / 365, cogs * drivers["dio"] / 365, cogs * drivers["dpo"] / 365
        delta_wc = (rec - o["receivables_m"]) + (inv - o["inventory_m"]) - (pay - o["payables_m"])
        cfo = ni + da + (delta_wc if fault == "wc_sign" else -delta_wc)
        capex = drivers["capex_ratio"] * rev
        div = drivers["payout_ratio"] * ni if ni > 0 else 0.0
        repaid = min(drivers["debt_repayment_m"], o["debt_m"])
        ppe = o["ppe_m"] + capex - (0.0 if fault == "ppe" else da)
        equity = o["equity_m"] + ni - (0.0 if fault == "dividends" else div)
        cash = o["cash_m"] + cfo - capex - div - repaid
        debt = o["debt_m"] - repaid
        o = {"revenue_m": rev, "cash_m": cash, "receivables_m": rec, "inventory_m": inv, "ppe_m": ppe, "payables_m": pay,
             "debt_m": debt, "equity_m": equity}
        out.append({"revenue_m": rev, "net_income_m": ni, "cash_from_operations_m": cfo, "capital_expenditure_m": -capex,
                    "dividends_paid_m": -div, "debt_repaid_m": -repaid, "cash_m": cash, "receivables_m": rec,
                    "inventory_m": inv, "ppe_m": ppe, "payables_m": pay, "debt_m": debt, "equity_m": equity,
                    "balance_check": (cash + rec + inv + ppe) - (pay + debt + equity)})
    return pd.DataFrame(out, index=pd.RangeIndex(1, len(out) + 1, name="year"))


def correct(opening, drivers, growth):
    return model(opening, drivers, growth)


def no_dividend_off_equity(opening, drivers, growth):
    return model(opening, drivers, growth, fault="dividends")


def no_depreciation_off_ppe(opening, drivers, growth):
    return model(opening, drivers, growth, fault="ppe")


def working_capital_sign(opening, drivers, growth):
    return model(opening, drivers, growth, fault="wc_sign")


def forecast_of(s, opening, drivers, growth, what):
    table = s.call("three_statement", opening, drivers, growth)
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(list(table.columns) == COLUMNS, f"`{what}` should have the columns {COLUMNS}; it has {list(table.columns)}.")
    expect.true(table.index.name == "year" and [int(y) for y in table.index] == list(range(1, len(growth) + 1)),
                f"`{what}` should be indexed by `year`, 1 to {len(growth)}; its index is {short(list(table.index))} named {table.index.name!r}.")
    return table


def compare(table, expected, columns, what):
    for year in expected.index:
        for c in columns:
            expect.close(float(table.loc[year, c]), float(expected.loc[year, c]), tol=1e-9, rel=1e-9, what=f"{what}.loc[{year}, {c!r}]")


def sound_tests(s):
    outcomes = s.run_tests({"three_statement": correct})
    sound = {name for name, ok, _ in outcomes if ok}
    return outcomes, sound


# ---- checks ------------------------------------------------------------------------------------------

GROWTH = [0.05, 0.08, -0.10, 0.03, 0.06]


@check("Revenue, profit and working capital in every year", concept="fin.driver_forecasting",
       feedback="Revenue compounds; D&A is a share of opening PP&E and interest a share of opening debt; tax is zero on "
       "a loss. Receivables come from revenue and DSO, inventory and payables from cost of sales and DIO or DPO.")
def income_and_working_capital(s):
    table = forecast_of(s, OPENING, DRIVERS, GROWTH, "three_statement(OPENING, DRIVERS, growth)")
    compare(table, correct(OPENING, DRIVERS, GROWTH), ["revenue_m", "net_income_m", "receivables_m", "inventory_m", "payables_m"], "model")


@check("Cash flows, with outflows negative", concept="fin.free_cash_flow",
       feedback="CFO is net income plus D&A minus the increase in working capital. Capex, dividends and repayments are "
       "outflows and carry a minus sign in the cash flow columns, as in the firm's statements.")
def cash_flows(s):
    table = forecast_of(s, OPENING, DRIVERS, GROWTH, "three_statement(OPENING, DRIVERS, growth)")
    compare(table, correct(OPENING, DRIVERS, GROWTH),
            ["cash_from_operations_m", "capital_expenditure_m", "dividends_paid_m", "debt_repaid_m"], "model")


@check("The balance sheet rolls forward and balances every year", concept="fin.three_statement_model",
       feedback="PP&E moves by capex less D&A, debt by the repayment, equity by net income less dividends, and cash by "
       "every cash flow. If all four are right, assets equal liabilities plus equity in every year.")
def balance_sheet(s):
    table = forecast_of(s, OPENING, DRIVERS, GROWTH, "three_statement(OPENING, DRIVERS, growth)")
    compare(table, correct(OPENING, DRIVERS, GROWTH), ["cash_m", "ppe_m", "debt_m", "equity_m", "balance_check"], "model")


@check("A loss year and a debt that runs out", category="edge", concept="fin.three_statement_model",
       feedback="In a loss year there is no tax and no dividend. A repayment never exceeds the debt outstanding, so debt "
       "stops at zero. The balance sheet still balances.")
def loss_and_debt(s):
    opening = dict(OPENING, debt_m=30.0, equity_m=290.0)
    drivers = dict(DRIVERS, opex_ratio=0.40, debt_repayment_m=25.0)
    growth = [0.02, -0.15, 0.04]
    table = forecast_of(s, opening, drivers, growth, "three_statement(...) with a loss and a small debt")
    compare(table, correct(opening, drivers, growth), COLUMNS, "model")


@check("Your tests pass against a correct model", category="quality", concept="se.unit_tests",
       feedback="Write at least three `test_` functions that call `three_statement`. A test that fails on a correct "
       "model is asserting something that is not true.")
def tests_pass(s):
    outcomes, sound = sound_tests(s)
    expect.true(len(outcomes) >= 3, f"Write at least three test functions; I found {len(outcomes)}.")
    failed = [(n, m) for n, ok, m in outcomes if not ok]
    if failed:
        raise CheckFailed(f"`{failed[0][0]}` fails against a correct model ({failed[0][1]}).")


@check("Your tests catch a dividend not taken off equity", category="quality", concept="se.unit_tests",
       feedback="A balance test catches it: cash falls by the dividend but equity does not. So does a test that equity "
       "grows by net income less dividends.")
def catches_dividends(s):
    s.expect_tests_catch("three_statement", no_dividend_off_equity, "pays dividends out of cash but never deducts them from equity")


@check("Your tests catch D&A not taken off PP&E", category="quality", concept="se.unit_tests",
       feedback="Depreciation added back in cash flow must also wear down PP&E. A balance test, or a test that PP&E "
       "moves by capex less D&A, catches the difference.")
def catches_ppe(s):
    s.expect_tests_catch("three_statement", no_depreciation_off_ppe, "never takes D&A off PP&E")


@check("Your tests catch a working-capital change with the wrong sign", category="quality", concept="se.unit_tests",
       feedback="This fault moves cash and the balance check, and makes a working-capital build add to operating cash "
       "flow. A balance test catches it, as does a test that slower collection reduces CFO.")
def catches_wc(s):
    s.expect_tests_catch("three_statement", working_capital_sign, "adds a working-capital build to operating cash flow instead of subtracting it")


@check("The inputs are not changed", category="quality", concept="fin.three_statement_model",
       feedback="Keep running balances in local variables; do not write back into `opening` or `drivers`.")
def no_mutation(s):
    s.expect_no_mutation("three_statement", dict(OPENING), dict(DRIVERS), list(GROWTH))
