import pandas as pd

DAYS = 365


def ratio(top, bottom):
    """top / bottom where bottom is positive; NaN where it is zero, negative or missing."""
    return (top / bottom).where(bottom > 0)


def quality_metrics(income, balance, cash_flow, securities):
    """Accrual ratio, cash conversion and working-capital days by (ticker, fiscal_year)."""
    opening = balance[["ticker", "fiscal_year", "total_assets_m"]].rename(columns={"total_assets_m": "opening_assets_m"})
    opening["fiscal_year"] = opening["fiscal_year"] + 1
    rows = (
        income[["ticker", "fiscal_year", "revenue_m", "cost_of_sales_m", "net_income_m"]]
        .merge(cash_flow[["ticker", "fiscal_year", "cash_from_operations_m"]], on=["ticker", "fiscal_year"], how="left")
        .merge(balance[["ticker", "fiscal_year", "total_assets_m", "receivables_m", "inventory_m", "payables_m"]],
               on=["ticker", "fiscal_year"], how="left")
        .merge(opening, on=["ticker", "fiscal_year"], how="left")
        .merge(securities[["ticker", "sector"]], on="ticker", how="left")
        .set_index(["ticker", "fiscal_year"])
        .sort_index()
    )
    average_assets = (rows["total_assets_m"] + rows["opening_assets_m"]) / 2
    has_working_capital = rows["sector"] != "Financials"
    metrics = pd.DataFrame(
        {
            "accrual_ratio": ratio(rows["net_income_m"] - rows["cash_from_operations_m"], average_assets),
            "cash_conversion": ratio(rows["cash_from_operations_m"], rows["net_income_m"]),
            "dso": ratio(rows["receivables_m"] * DAYS, rows["revenue_m"]).where(has_working_capital),
            "dio": ratio(rows["inventory_m"] * DAYS, rows["cost_of_sales_m"]).where(has_working_capital),
            "dpo": ratio(rows["payables_m"] * DAYS, rows["cost_of_sales_m"]).where(has_working_capital),
        }
    )
    return metrics.astype(float)


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
cash_flow = pd.read_csv("cash_flow.csv")
securities = pd.read_csv("securities.csv")

metrics = quality_metrics(income, balance, cash_flow, securities)
print(metrics.loc["TMH"].round(3))
print(metrics.xs(2025, level="fiscal_year")["accrual_ratio"].sort_values().round(4).iloc[[0, 1, -2, -1]])
