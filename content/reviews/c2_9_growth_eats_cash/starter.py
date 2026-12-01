def cash_forecast(cash_m, receivables_m, revenue_m, growth, ebitda_margin, capex_m, dso):
    """Year-end cash for each year of growth, with receivables tying up cash."""
    ...


print(cash_forecast(4.0, 14.79, 60.0, [0.25, 0.25, 0.25], 0.08, 3.0, 90.0))
