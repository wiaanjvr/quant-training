import pandas as pd

def ratio(top, bottom):
    """top / bottom where bottom is positive; NaN where it is zero, negative or missing."""
    return (top / bottom).where(bottom > 0)


def profitability(income, balance):
    """Margins and ROIC for every company and year in `income`, indexed by (ticker, fiscal_year)."""
    merged = income.merge(balance, on=["ticker", "fiscal_year"], how="left", suffixes=("", "_balance"))
    merged = merged.set_index(["ticker", "fiscal_year"]).sort_index()
    invested = merged["total_equity_m"] + merged["short_term_debt_m"] + merged["long_term_debt_m"] - merged["cash_m"]
    tax_rate = (merged["tax_expense_m"] / merged["pre_tax_income_m"]).where(merged["pre_tax_income_m"] > 0, 0.0)
    return pd.DataFrame(
        {
            "gross_margin": ratio(merged["gross_profit_m"], merged["revenue_m"]),
            "operating_margin": ratio(merged["operating_profit_m"], merged["revenue_m"]),
            "net_margin": ratio(merged["net_income_m"], merged["revenue_m"]),
            "roic": ratio(merged["operating_profit_m"] * (1 - tax_rate), invested),
        }
    ).astype(float)


def movers(measures, securities, measure, fiscal_year=2025):
    """Each company's change in `measure` against its own history and against its sector's median change."""
    sectors = securities.set_index("ticker")["sector"]
    wide = measures[measure].unstack("fiscal_year").reindex(sectors.index)
    earlier = [year for year in wide.columns if year < fiscal_year]
    table = pd.DataFrame({"sector": sectors, "latest": wide.get(fiscal_year), "baseline": wide[earlier].mean(axis=1)})
    table["own_change"] = table["latest"] - table["baseline"]
    table["sector_change"] = table.groupby("sector")["own_change"].transform("median")
    table["relative_change"] = table["own_change"] - table["sector_change"]
    table.index.name = "ticker"
    order = table.assign(size=table["relative_change"].abs(), name=table.index).sort_values(
        ["size", "name"], ascending=[False, True], na_position="last"
    )
    return table.loc[order.index]


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
coverage = securities[~securities["sector"].isin(["Financials", "Real Estate", "Utilities"])]

measures = profitability(income, balance)
print(movers(measures, coverage, "operating_margin").head(3).round(4))
print(movers(measures, coverage, "roic").head(3).round(4))
