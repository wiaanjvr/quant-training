import pandas as pd


def operating_margins(pnl):
    """Operating margin by fiscal year, oldest first."""
    table = pnl.sort_values("fiscal_year").set_index("fiscal_year")
    profit = table["fee_revenue_m"] - table["staff_costs_m"] - table["premises_and_systems_m"]
    return profit / table["fee_revenue_m"]


def revenue_cagr(pnl):
    """Compound annual growth rate of fee revenue, first fiscal year to last."""
    table = pnl.sort_values("fiscal_year")
    first, last = table.iloc[0], table.iloc[-1]
    years = last["fiscal_year"] - first["fiscal_year"]
    return (last["fee_revenue_m"] / first["fee_revenue_m"]) ** (1 / years) - 1


pnl = pd.DataFrame({
    "fiscal_year": [2022, 2023, 2024, 2025],
    "fee_revenue_m": [18.40, 19.90, 22.10, 24.60],
    "staff_costs_m": [9.10, 10.20, 11.80, 13.40],
    "premises_and_systems_m": [3.20, 3.50, 3.90, 4.40],
})
print(operating_margins(pnl).round(4))
print("Fee revenue CAGR:", round(revenue_cagr(pnl), 4))
