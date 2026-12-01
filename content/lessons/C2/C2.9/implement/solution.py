import numpy as np
import pandas as pd


def forecast_income(revenue_m, growth, drivers, base_year):
    """Driver-based income statement for the years after `base_year`, computed with arrays."""
    revenue = revenue_m * np.cumprod(1 + np.asarray(growth, dtype=float))
    gross_profit = revenue * drivers["gross_margin"]
    ebitda = gross_profit - revenue * drivers["opex_ratio"]
    operating_profit = ebitda - revenue * drivers["da_ratio"]
    pre_tax = operating_profit - drivers["interest_m"]
    tax = np.where(pre_tax > 0, drivers["tax_rate"] * pre_tax, 0.0)
    years = pd.Index(np.arange(base_year + 1, base_year + 1 + len(revenue)), name="fiscal_year")
    return pd.DataFrame(
        {
            "revenue_m": revenue,
            "gross_profit_m": gross_profit,
            "ebitda_m": ebitda,
            "operating_profit_m": operating_profit,
            "pre_tax_income_m": pre_tax,
            "tax_expense_m": tax,
            "net_income_m": pre_tax - tax,
        },
        index=years,
    ).astype(float)


drivers = {"gross_margin": 0.42, "opex_ratio": 0.29, "da_ratio": 0.025, "interest_m": 6.0, "tax_rate": 0.25}
print(forecast_income(1203.22, [0.06, 0.05, 0.04], drivers, 2025).round(2))
