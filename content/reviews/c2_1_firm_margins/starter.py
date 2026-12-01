import pandas as pd


def operating_margins(pnl):
    """Operating margin by fiscal year, oldest first."""
    ...


def revenue_cagr(pnl):
    """Compound annual growth rate of fee revenue, first fiscal year to last."""
    ...


pnl = pd.DataFrame({
    "fiscal_year": [2022, 2023, 2024, 2025],
    "fee_revenue_m": [18.40, 19.90, 22.10, 24.60],
    "staff_costs_m": [9.10, 10.20, 11.80, 13.40],
    "premises_and_systems_m": [3.20, 3.50, 3.90, 4.40],
})
print(pnl)
