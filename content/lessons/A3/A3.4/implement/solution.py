import pandas as pd


def attach_securities(holdings, securities):
    """Holdings with the sector and currency of each ticker from the security master, one row per holding."""
    return holdings.merge(
        securities[["ticker", "sector", "currency"]], on="ticker", how="left", validate="many_to_one"
    )


def unmatched_tickers(holdings, securities):
    """Sorted list of the tickers held that are missing from the security master, each once."""
    merged = holdings.merge(securities[["ticker"]], on="ticker", how="left", indicator=True)
    missing = merged.loc[merged["_merge"] == "left_only", "ticker"]
    return sorted(set(missing))


def sector_weights(book):
    """One row per account and sector: account_id, sector, market_value, weight within the account."""
    table = book.groupby(["account_id", "sector"], as_index=False)["market_value"].sum()
    account_total = table.groupby("account_id")["market_value"].transform("sum")
    table["weight"] = table["market_value"] / account_total
    return table.sort_values(["account_id", "weight"], ascending=[True, False], ignore_index=True)


def concentrated(weights, limit):
    """Rows of weights with a weight above limit, largest first."""
    heavy = weights.query("weight > @limit")
    return heavy.sort_values("weight", ascending=False, ignore_index=True)


# Try your functions here. Run executes this file; Submit assesses the functions.
holdings = pd.read_csv("holdings.csv")
securities = pd.read_csv("securities.csv")

book = attach_securities(holdings, securities)
print(len(holdings), "holdings,", len(book), "rows after the join; unmatched:", unmatched_tickers(holdings, securities))
weights = sector_weights(book)
print(len(weights), "account-sector rows")
print(concentrated(weights, 0.40))
