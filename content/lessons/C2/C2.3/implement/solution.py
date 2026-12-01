import pandas as pd


def company(table, ticker):
    """One company's rows, indexed by fiscal year, oldest first."""
    rows = table[table["ticker"] == ticker]
    if rows.empty:
        raise ValueError(f"no statements for {ticker!r}")
    return rows.set_index("fiscal_year").sort_index()


def operating_cash_bridge(income, balance, ticker):
    """Net income to cash from operations, rebuilt from the income statement and two balance sheets."""
    company_income, company_balance = company(income, ticker), company(balance, ticker)
    working_capital = company_balance["receivables_m"] + company_balance["inventory_m"] - company_balance["payables_m"]
    bridge = pd.DataFrame({
        "net_income_m": company_income["net_income_m"],
        "non_cash_m": company_income["depreciation_amortisation_m"] + company_income["impairment_m"],
        "change_in_working_capital_m": -working_capital.diff(),    # a rise in working capital absorbs cash
    }).dropna()                                                    # years without both statements, or without last year's balance sheet
    bridge["cash_from_operations_m"] = bridge.sum(axis=1)
    bridge["accruals_m"] = bridge["net_income_m"] - bridge["cash_from_operations_m"]
    bridge.index = bridge.index.astype(int)
    return bridge


def free_cash_flow(cash_flow, ticker):
    """Cash from operations plus the (negative) investment in assets, per fiscal year."""
    flows = company(cash_flow, ticker)
    return flows["cash_from_operations_m"] + flows["capital_expenditure_m"] + flows["capitalised_development_m"]


income = pd.read_csv("linnet_income_statement.csv")
balance = pd.read_csv("linnet_balance_sheet.csv")
cash_flow = pd.read_csv("linnet_cash_flow.csv")
bridge = operating_cash_bridge(income, balance, "LNT")
bridge["free_cash_flow_m"] = free_cash_flow(cash_flow, "LNT")
print(bridge.round(2).to_string())
