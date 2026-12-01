import pandas as pd

COLUMNS = ["roic_first", "roic_last", "reinvestment_rate", "incremental_roic", "value_creating"]


def nopat_and_capital(income, balance):
    """NOPAT and invested capital per company-year, each as a ticker-by-year table."""
    both = income.merge(balance, on=["ticker", "fiscal_year", "currency"], validate="one_to_one")
    tax_rate = (both["tax_expense_m"] / both["pre_tax_income_m"]).where(both["pre_tax_income_m"] > 0, 0.0)
    both["nopat"] = both["operating_profit_m"] * (1 - tax_rate)
    both["invested_capital"] = both["total_equity_m"] + both["short_term_debt_m"] + both["long_term_debt_m"] - both["cash_m"]
    nopat = both.pivot(index="ticker", columns="fiscal_year", values="nopat")
    capital = both.pivot(index="ticker", columns="fiscal_year", values="invested_capital")
    return nopat, capital


def capital_allocation(income, balance, securities, tickers, first_year, last_year, hurdle):
    """ROIC now and then, how much profit was reinvested, and what the new capital earned."""
    sector = securities.set_index("ticker")["sector"]
    financial = [t for t in tickers if sector.get(t) == "Financials"]
    if financial:
        raise ValueError(f"ROIC is not meaningful for Financials: {financial}")

    nopat, capital = nopat_and_capital(income, balance)
    years = list(range(first_year, last_year + 1))
    nopat = nopat.reindex(index=tickers, columns=years)
    capital = capital.reindex(index=tickers, columns=years)
    if nopat.isna().any().any() or capital.isna().any().any():
        raise ValueError(f"missing statements for some of {tickers} between {first_year} and {last_year}")

    added_capital = capital[last_year] - capital[first_year]
    later_nopat = nopat[years[1:]].sum(axis=1)
    table = pd.DataFrame(index=pd.Index(tickers, name="ticker"))
    table["roic_first"] = nopat[first_year] / capital[first_year]
    table["roic_last"] = nopat[last_year] / capital[last_year]
    table["reinvestment_rate"] = (added_capital / later_nopat).where(later_nopat > 0)
    table["incremental_roic"] = ((nopat[last_year] - nopat[first_year]) / added_capital).where(added_capital > 0)
    table["value_creating"] = table["incremental_roic"] > hurdle          # NaN compares as False
    return table[COLUMNS]


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
utilities = ["MSG", "EMW", "FEL", "HVU", "KGN", "WRW"]
print(capital_allocation(income, balance, securities, utilities, 2021, 2025, 0.08).round(4).to_string())
