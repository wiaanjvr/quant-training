def wacc_market_debt(shares, price, debt_face, debt_price, cost_of_equity, cost_of_debt, tax_rate):
    """WACC with equity and debt both at market value."""
    equity = shares * price
    debt = debt_face * debt_price / 100
    total = equity + debt
    return equity / total * cost_of_equity + debt / total * cost_of_debt * (1 - tax_rate)
