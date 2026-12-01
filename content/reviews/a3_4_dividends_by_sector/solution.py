import pandas as pd


def dividends_by_sector(transactions, securities, year):
    """Dividends received in year, totalled by currency and sector, largest first within each currency."""
    in_year = (transactions["date"] >= f"{year}-01-01") & (transactions["date"] <= f"{year}-12-31")
    dividends = transactions.loc[(transactions["type"] == "DIVIDEND") & in_year]
    dividends = dividends.merge(securities[["ticker", "sector"]], on="ticker", how="left", validate="many_to_one")
    totals = dividends.groupby(["currency", "sector"], as_index=False)["amount"].sum()
    return totals.sort_values(["currency", "amount"], ascending=[True, False], ignore_index=True)


transactions = pd.read_csv("transactions.csv")
securities = pd.read_csv("securities.csv")
print(dividends_by_sector(transactions, securities, 2026))
