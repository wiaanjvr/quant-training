import pandas as pd

COLUMNS = ["net_income_m", "non_cash_items_m", "change_in_working_capital_m", "cash_from_operations_m",
           "investment_in_assets_m", "free_cash_flow_m", "acquisitions_and_disposals_m", "financing_m",
           "net_change_in_cash_m"]


def company(table, ticker):
    rows = table[table["ticker"] == ticker]
    if rows.empty:
        raise ValueError(f"no statements for {ticker!r}")
    return rows.set_index("fiscal_year").sort_index()


def check_articulation(inc, bal, flows):
    """Assert, in order, that the cash flow statement agrees with the income statement and both balance sheets."""
    years = flows.index
    working_capital = bal["receivables_m"] + bal["inventory_m"] - bal["payables_m"]
    debt = bal["short_term_debt_m"] + bal["long_term_debt_m"]
    buy_backs = flows["shares_issued_repurchased_m"].clip(upper=0)
    identities = [
        ("net_income_m", flows["net_income_m"], inc["net_income_m"]),
        ("change_in_working_capital_m", flows["change_in_working_capital_m"], -working_capital.diff()),
        ("net_borrowing_m", flows["net_borrowing_m"], debt.diff()),
        ("cash_start_m", flows["cash_start_m"], bal["cash_m"].shift()),
        ("cash_end_m", flows["cash_end_m"], flows["cash_start_m"] + flows["cash_from_operations_m"]
         + flows["cash_from_investing_m"] + flows["cash_from_financing_m"]),
        ("cash_end_m", flows["cash_end_m"], bal["cash_m"]),
        ("retained_earnings_m", bal["retained_earnings_m"], bal["retained_earnings_m"].shift()
         + inc["net_income_m"] + flows["dividends_paid_m"] + buy_backs),
    ]
    for column, reported, expected in identities:
        gap = (reported.reindex(years) - expected.reindex(years)).abs()
        broken = gap[~(gap <= 0.005)]                       # NaN (a missing year) counts as broken too
        assert broken.empty, f"{column} does not tie in {broken.index[0]}"


def reconcile(income, balance, cash_flow, ticker):
    """Net income to the change in cash, line by line, after proving the three statements tie."""
    inc, bal, flows = company(income, ticker), company(balance, ticker), company(cash_flow, ticker)
    check_articulation(inc, bal, flows)

    r = pd.DataFrame(index=flows.index.astype(int))
    r["net_income_m"] = flows["net_income_m"]
    r["non_cash_items_m"] = flows["depreciation_amortisation_m"] + flows["impairment_m"] + flows["other_non_cash_m"]
    r["change_in_working_capital_m"] = flows["change_in_working_capital_m"]
    r["cash_from_operations_m"] = r["net_income_m"] + r["non_cash_items_m"] + r["change_in_working_capital_m"]
    r["investment_in_assets_m"] = flows["capital_expenditure_m"] + flows["capitalised_development_m"]
    r["free_cash_flow_m"] = r["cash_from_operations_m"] + r["investment_in_assets_m"]
    r["acquisitions_and_disposals_m"] = flows["acquisitions_m"] + flows["disposals_m"]
    r["financing_m"] = flows["net_borrowing_m"] + flows["shares_issued_repurchased_m"] + flows["dividends_paid_m"]
    r["net_change_in_cash_m"] = r["free_cash_flow_m"] + r["acquisitions_and_disposals_m"] + r["financing_m"]
    return r[COLUMNS]


income = pd.read_csv("linnet_income_statement.csv")
balance = pd.read_csv("linnet_balance_sheet.csv")
cash_flow = pd.read_csv("linnet_cash_flow.csv")
print(reconcile(income, balance, cash_flow, "LNT").T.round(2).to_string())
