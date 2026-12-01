import pandas as pd

BOOK_COLUMNS = [
    "account_id", "client_id", "ticker", "sector", "currency", "base_currency", "market_value", "value_base",
]


def rates_as_at(fx_rates, date):
    """Dict of currency -> US dollars per unit on date, including USD. Raises ValueError if there are none."""
    day = fx_rates.loc[fx_rates["date"] == date]
    if len(day) == 0:
        raise ValueError(f"no exchange rates for {date}")
    rates = {currency: rate for currency, rate in zip(day["currency"], day["usd_per_unit"])}
    rates["USD"] = 1.0
    return rates


def family_book(holdings, securities, accounts, clients, rates):
    """One row per holding with its family, sector, currencies and value in the family's base currency."""
    book = (
        holdings.merge(securities[["ticker", "sector", "currency"]], on="ticker", how="left", validate="many_to_one")
        .merge(accounts[["account_id", "client_id"]], on="account_id", how="left", validate="many_to_one")
        .merge(clients[["client_id", "base_currency"]], on="client_id", how="left", validate="many_to_one")
    )
    book["value_base"] = book["market_value"] * book["currency"].map(rates) / book["base_currency"].map(rates)
    return book[BOOK_COLUMNS]


def currency_exposure(book):
    """One row per family and currency: client_id, currency, value_base, weight within the family."""
    table = book.groupby(["client_id", "currency"], as_index=False)["value_base"].sum()
    table["weight"] = table["value_base"] / table.groupby("client_id")["value_base"].transform("sum")
    return table.sort_values(["client_id", "weight"], ascending=[True, False], ignore_index=True)


def outside_base(book, clients):
    """One row per family: client_id, name, base_currency, outside_weight; largest first."""
    frame = book.copy()
    frame["outside"] = (frame["currency"] != frame["base_currency"]) * frame["value_base"]
    per_family = frame.groupby("client_id", as_index=False).agg(
        outside=("outside", "sum"), total=("value_base", "sum")
    )
    per_family["outside_weight"] = per_family["outside"] / per_family["total"]
    table = per_family.merge(
        clients[["client_id", "name", "base_currency"]], on="client_id", how="left", validate="one_to_one"
    )
    table = table[["client_id", "name", "base_currency", "outside_weight"]]
    return table.sort_values(["outside_weight", "client_id"], ascending=[False, True], ignore_index=True)


# Try your functions here. Run executes this file; Submit assesses the functions.
holdings = pd.read_csv("holdings.csv")
securities = pd.read_csv("securities.csv")
accounts = pd.read_csv("accounts.csv")
clients = pd.read_csv("clients.csv")
fx_rates = pd.read_csv("fx_rates.csv")

rates = rates_as_at(fx_rates, "2026-10-30")
book = family_book(holdings, securities, accounts, clients, rates)
print(len(book), "rows; rates:", rates)
print(currency_exposure(book).head(8))
print(outside_base(book, clients).head(5))
