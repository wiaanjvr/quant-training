import pandas as pd


def free_cash_flows(feed):
    """Operating cash, free cash flow and FCFE from a feed of unsigned amounts with directions."""
    ...


feed = pd.DataFrame({
    "line": ["net_income", "depreciation_amortisation", "impairment", "working_capital",
             "capital_expenditure", "capitalised_development", "net_borrowing"],
    "amount": [41.20, 18.70, 0.00, 6.30, 22.40, 3.10, 9.00],
    "direction": ["in", "in", "in", "out", "out", "out", "out"],
})
print(feed)
