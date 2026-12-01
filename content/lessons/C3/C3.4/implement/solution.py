import pandas as pd


def historical_fcff(income, cash_flow, ticker):
    """Free cash flow to the firm by fiscal year, from the statements."""
    inc = income[income["ticker"] == ticker].set_index("fiscal_year").sort_index()
    cf = cash_flow[cash_flow["ticker"] == ticker].set_index("fiscal_year").sort_index()
    tax_rate = (inc["tax_expense_m"] / inc["pre_tax_income_m"]).where(inc["pre_tax_income_m"] > 0, 0.0)
    nopat = inc["operating_profit_m"] * (1 - tax_rate)
    non_cash = inc["depreciation_amortisation_m"] + inc["impairment_m"] + cf["other_non_cash_m"]
    investment = cf["change_in_working_capital_m"] + cf["capital_expenditure_m"] + cf["capitalised_development_m"]
    return nopat + non_cash + investment            # outflows are negative in the statement, so they are added


def fcfe_from_fcff(fcff, interest_expense, tax_rate, net_borrowing):
    """Free cash flow to equity from free cash flow to the firm."""
    return fcff - interest_expense * (1 - tax_rate) + net_borrowing


# Scratch area: Blackwater Logistics, FY2021 to FY2025.
income = pd.read_csv("income_statement.csv")
cash_flow = pd.read_csv("cash_flow.csv")
fcff = historical_fcff(income, cash_flow, "BKL")
dataset_fcf = cash_flow[cash_flow["ticker"] == "BKL"].set_index("fiscal_year")["free_cash_flow_m"]
print(pd.DataFrame({"fcff": fcff.round(2), "free_cash_flow_m": dataset_fcf}))

fy25 = income[(income["ticker"] == "BKL") & (income["fiscal_year"] == 2025)].iloc[0]
cf25 = cash_flow[(cash_flow["ticker"] == "BKL") & (cash_flow["fiscal_year"] == 2025)].iloc[0]
t25 = fy25["tax_expense_m"] / fy25["pre_tax_income_m"]
print("FY2025 FCFE:", round(fcfe_from_fcff(fcff[2025], fy25["interest_expense_m"], t25, cf25["net_borrowing_m"]), 2))
