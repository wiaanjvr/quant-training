def cash_forecast(cash_m, receivables_m, revenue_m, growth, ebitda_margin, capex_m, dso):
    """Year-end cash for each year of growth, with receivables tying up cash."""
    revenue, receivables, cash = revenue_m, receivables_m, cash_m
    balances = []
    for g in growth:
        revenue = revenue * (1 + g)
        new_receivables = revenue * dso / 365
        operating_cash = revenue * ebitda_margin - (new_receivables - receivables)
        cash = cash + operating_cash - capex_m
        receivables = new_receivables
        balances.append(cash)
    return balances


print(cash_forecast(4.0, 14.79, 60.0, [0.25, 0.25, 0.25], 0.08, 3.0, 90.0))
