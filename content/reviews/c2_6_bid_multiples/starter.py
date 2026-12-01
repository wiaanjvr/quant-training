def bid_multiples(offer_per_share, shares_m, short_term_debt_m, long_term_debt_m, cash_m, ebitda_m, net_income_m):
    """EV/EBITDA and P/E implied by a cash offer per share; NaN where the denominator is not positive."""
    ...


print(bid_multiples(6.40, 42.5, 18.0, 96.0, 41.0, 38.2, 17.9))
