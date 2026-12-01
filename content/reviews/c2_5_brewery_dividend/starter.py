def payout_check(accounts):
    """Basic EPS on average shares, payout ratio, and dividend cover by free cash flow."""
    ...


accounts = {
    "net_income": 8.40, "shares_open": 21.0, "shares_close": 21.0, "dps": 0.22,
    "free_cash_flow": 3.93, "dividends_paid": 4.62,
}
print(payout_check(accounts))
