import pandas as pd

MARGINS = {
    "gross_margin": "gross_profit_m",
    "ebitda_margin": "ebitda_m",
    "operating_margin": "operating_profit_m",
    "net_margin": "net_income_m",
}


def add_margins(income):
    """A new table: income plus gross, EBITDA, operating and net margins and revenue growth."""
    table = income.copy()
    for margin, line in MARGINS.items():
        table[margin] = table[line] / table["revenue_m"]
    # Growth compares each company with its own previous year, so order the years within each ticker first.
    ordered = table.sort_values(["ticker", "fiscal_year"])
    table["revenue_growth"] = ordered.groupby("ticker")["revenue_m"].pct_change()   # aligned on the index
    return table


def cagr(first_value, last_value, years):
    """Compound annual growth rate from first_value to last_value over `years` years; NaN if either is not positive."""
    if first_value <= 0 or last_value <= 0:
        return float("nan")
    return (last_value / first_value) ** (1 / years) - 1


income = pd.read_csv("income_statement.csv")
table = add_margins(income)
tmh = table[table["ticker"] == "TMH"].set_index("fiscal_year")
print(tmh[["gross_margin", "ebitda_margin", "operating_margin", "net_margin", "revenue_growth"]].round(4).to_string())
print("TMH revenue CAGR FY2021-FY2025:", round(cagr(tmh.loc[2021, "revenue_m"], tmh.loc[2025, "revenue_m"], 4), 4))
