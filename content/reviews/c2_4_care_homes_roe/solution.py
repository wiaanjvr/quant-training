import pandas as pd


def dupont(accounts):
    """Net margin, asset turnover, equity multiplier and ROE by fiscal year."""
    books = accounts.sort_values("fiscal_year").set_index("fiscal_year")
    return pd.DataFrame({
        "net_margin": books["net_income"] / books["revenue"],
        "asset_turnover": books["revenue"] / books["total_assets"],
        "equity_multiplier": books["total_assets"] / books["total_equity"],
        "roe": books["net_income"] / books["total_equity"],
    })


accounts = pd.DataFrame({
    "fiscal_year": [2023, 2024, 2025],
    "revenue": [150.0, 153.0, 156.0],
    "net_income": [12.0, 12.6, 13.2],
    "total_assets": [240.0, 245.0, 250.0],
    "total_equity": [120.0, 84.0, 82.5],
})
print(dupont(accounts).round(4))
