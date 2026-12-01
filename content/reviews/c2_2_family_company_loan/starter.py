def loan_ratios(accounts):
    """Net debt, net debt to EBITDA (None without EBITDA) and interest cover."""
    ...


accounts = {
    "cash": 2.40, "overdraft": 1.80, "term_loan": 11.50, "asset_finance": 4.20,
    "ebitda": 6.20, "operating_profit": 3.10, "interest": 0.92,
}
print(loan_ratios(accounts))
