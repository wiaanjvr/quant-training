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


# Your tests, and cash_flow_pack, below.
