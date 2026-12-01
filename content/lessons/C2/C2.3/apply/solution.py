import pandas as pd


# Dev's functions for the cash flow page. Tobias will not use them until they are tested.
def tax_rate(pre_tax_income, tax_expense):
    """Tax as a share of pre-tax income; 0.0 when there is no pre-tax profit."""
    if pre_tax_income <= 0:
        return 0.0
    return tax_expense / pre_tax_income


def free_cash_flow(cash_from_operations, capital_expenditure, capitalised_development):
    """The firm's FCF. The two investment lines are negative, as filed."""
    return cash_from_operations + capital_expenditure + capitalised_development


def fcff(fcf, interest_expense, t):
    """Free cash flow to the firm: FCF plus interest after the tax it saved, at tax rate t."""
    return fcf + interest_expense * (1 - t)


def fcfe(fcf, net_borrowing):
    """Free cash flow to equity: FCF plus net borrowing (negative when debt was repaid)."""
    return fcf + net_borrowing


def close(a, b):
    return abs(a - b) < 1e-9


def test_free_cash_flow_adds_negative_investment():
    # 100 from operations, 40 of capex and 10 of development (both outflows, negative): 50 left
    assert close(free_cash_flow(100.0, -40.0, -10.0), 50.0)
    assert close(free_cash_flow(22.96, -50.20, 0.0), -27.24)


def test_fcff_adds_back_interest_after_tax():
    # 8 of interest saved 2 of tax at 25%: the firm's providers of capital get 6 more than FCF
    assert close(fcff(50.0, 8.0, 0.25), 56.0)
    assert close(fcff(-27.24, 1.72, 0.25), -25.95)


def test_fcfe_counts_borrowing_for_shareholders():
    assert close(fcfe(50.0, 20.0), 70.0)
    assert close(fcfe(50.0, -20.0), 30.0)        # repaying debt leaves less for shareholders


def test_tax_rate_is_zero_without_a_profit():
    assert close(tax_rate(200.0, 50.0), 0.25)
    assert tax_rate(0.0, 0.0) == 0.0
    assert tax_rate(-10.0, 2.0) == 0.0


def cash_flow_pack(income, cash_flow, ticker):
    """Free cash flow, tax rate, FCFF and FCFE for one company, one row per fiscal year."""
    both = income[income["ticker"] == ticker].merge(
        cash_flow[cash_flow["ticker"] == ticker], on=["ticker", "fiscal_year"], suffixes=("", "_cf"), validate="one_to_one"
    ).sort_values("fiscal_year").set_index("fiscal_year")
    pack = pd.DataFrame(index=both.index)
    pack["free_cash_flow_m"] = free_cash_flow(both["cash_from_operations_m"], both["capital_expenditure_m"],
                                              both["capitalised_development_m"])
    pack["tax_rate"] = [tax_rate(p, t) for p, t in zip(both["pre_tax_income_m"], both["tax_expense_m"])]
    pack["fcff_m"] = fcff(pack["free_cash_flow_m"], both["interest_expense_m"], pack["tax_rate"])
    pack["fcfe_m"] = fcfe(pack["free_cash_flow_m"], both["net_borrowing_m"])
    return pack


income = pd.read_csv("linnet_income_statement.csv")
cash_flow = pd.read_csv("linnet_cash_flow.csv")
print(cash_flow_pack(income, cash_flow, "LNT").round(4).to_string())
