import pandas as pd

from qcheck import CheckFailed, check, expect, short

LINES = ["net_income", "depreciation_amortisation", "impairment", "working_capital",
         "capital_expenditure", "capitalised_development", "net_borrowing"]


def feed(amounts, directions):
    return pd.DataFrame({"line": LINES, "amount": amounts, "direction": directions})


def result(s, frame):
    got = s.call("free_cash_flows", frame)
    if not isinstance(got, dict) or set(got) != {"cash_from_operations", "free_cash_flow", "fcfe"}:
        raise CheckFailed(f"`free_cash_flows(feed)` should return a dict with cash_from_operations, free_cash_flow "
                          f"and fcfe; it returned {short(got)}.")
    return got


@check("Operating cash and free cash flow with outflows subtracted", concept="fin.cash_flow_statement",
       feedback="An outflow reduces cash: the working-capital line and both investment lines are subtracted here.")
def visible(s):
    got = result(s, feed([41.20, 18.70, 0.00, 6.30, 22.40, 3.10, 9.00], ["in", "in", "in", "out", "out", "out", "out"]))
    expect.close(got["cash_from_operations"], 41.20 + 18.70 - 6.30, tol=1e-9, what='free_cash_flows(feed)["cash_from_operations"]')
    expect.close(got["free_cash_flow"], 53.60 - 22.40 - 3.10, tol=1e-9, what='free_cash_flows(feed)["free_cash_flow"]')


@check("Repaying debt reduces FCFE", concept="fin.free_cash_flow",
       feedback="FCFE adds net borrowing with its sign: new debt is an inflow, repayment an outflow.")
def repaid(s):
    got = result(s, feed([41.20, 18.70, 0.00, 6.30, 22.40, 3.10, 9.00], ["in", "in", "in", "out", "out", "out", "out"]))
    expect.close(got["fcfe"], 28.10 - 9.00, tol=1e-9, what='free_cash_flows(feed)["fcfe"]')


@check("A loss, an impairment, released working capital and new borrowing", category="edge",
       concept="fin.free_cash_flow",
       feedback="Apply each row's own direction: a loss is an outflow on the net income line, and working capital "
       "can release cash as well as absorb it.")
def other_year(s):
    got = result(s, feed([12.50, 9.40, 30.00, 4.20, 11.00, 0.00, 15.00], ["out", "in", "in", "in", "out", "out", "in"]))
    expect.close(got["cash_from_operations"], -12.50 + 9.40 + 30.00 + 4.20, tol=1e-9, what="cash_from_operations")
    expect.close(got["free_cash_flow"], 31.10 - 11.00, tol=1e-9, what="free_cash_flow")
    expect.close(got["fcfe"], 20.10 + 15.00, tol=1e-9, what="fcfe")
