import numpy as np
import pandas as pd

BOOK_SECTORS = ["Financials", "Real Estate"]


def ratio(top, bottom):
    """top / bottom where bottom is positive; NaN where it is zero, negative or missing."""
    return (top / bottom).where(bottom > 0)


def relative_value(income, balance, securities, close, fiscal_year=2025):
    """Each company's multiple on its sector's basis, the sector median, and its premium to that median."""
    tickers = pd.Index(sorted(securities["ticker"]), name="ticker")
    sector = securities.set_index("ticker")["sector"].reindex(tickers)
    inc = income[income["fiscal_year"] == fiscal_year].set_index("ticker").reindex(tickers)
    bal = balance[balance["fiscal_year"] == fiscal_year].set_index("ticker").reindex(tickers)

    market_cap = close.reindex(tickers).astype(float) * bal["shares_year_end_m"]
    net_debt = bal["short_term_debt_m"] + bal["long_term_debt_m"] - bal["cash_m"]
    pb = ratio(market_cap, bal["total_equity_m"])
    ev_ebitda = ratio(market_cap + net_debt, inc["ebitda_m"])

    on_book = sector.isin(BOOK_SECTORS)
    table = pd.DataFrame(
        {
            "sector": sector,
            "basis": np.where(on_book, "pb", "ev_ebitda"),
            "multiple": pb.where(on_book, ev_ebitda).astype(float),
        },
        index=tickers,
    )
    table["sector_median"] = table.groupby("sector")["multiple"].transform("median")
    table["premium"] = table["multiple"] / table["sector_median"] - 1
    return table


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
close = prices.sort_values("date").groupby("ticker")["close"].last()

table = relative_value(income, balance, securities, close)
print(table.sort_values(["sector", "premium"]).round(3).to_string())
