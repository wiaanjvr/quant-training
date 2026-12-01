import pandas as pd

LINES = {
    "revenue_cagr": "revenue_m",
    "ebitda_cagr": "ebitda_m",
    "operating_profit_cagr": "operating_profit_m",
    "net_income_cagr": "net_income_m",
}
MARGINS = {"ebitda_margin_change": "ebitda_m", "operating_margin_change": "operating_profit_m"}


def growth_ladder(income, tickers, first_year, last_year):
    """Revenue, EBITDA, operating profit and net income CAGRs, and margin changes, one row per ticker."""
    by_year = income.set_index(["fiscal_year", "ticker"])
    try:
        first = by_year.loc[first_year].reindex(tickers)
        last = by_year.loc[last_year].reindex(tickers)
    except KeyError:
        raise ValueError(f"no statements for {first_year} or {last_year}") from None
    missing = first["revenue_m"].isna() | last["revenue_m"].isna()
    if missing.any():
        raise ValueError(f"no statement for {list(missing[missing].index)} in {first_year} or {last_year}")

    years = last_year - first_year
    ladder = pd.DataFrame(index=pd.Index(tickers, name="ticker"))
    for column, line in LINES.items():
        multiple = (last[line] / first[line]).where((first[line] > 0) & (last[line] > 0))   # none from or to a loss
        ladder[column] = multiple ** (1 / years) - 1
    for column, line in MARGINS.items():
        ladder[column] = last[line] / last["revenue_m"] - first[line] / first["revenue_m"]
    return ladder


income = pd.read_csv("income_statement.csv")
print(growth_ladder(income, ["TMH", "MSG", "SBT", "HLD"], 2021, 2025).round(4).to_string())
print(growth_ladder(income, ["SBT", "HXR"], 2024, 2025).round(4).to_string())
