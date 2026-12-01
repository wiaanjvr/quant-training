import pandas as pd


def usd_values(holdings, fx):
    """A copy of `holdings` with a usd_value column: market_value converted at fx (US dollars per unit)."""
    rates = holdings["currency"].map(fx)
    converted = holdings.copy()
    converted["usd_value"] = converted["market_value"] * rates     # dollars per unit: multiply
    return converted


holdings = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv")[["account_id", "currency"]], on="account_id")
rates = pd.read_csv("fx_rates.csv")
fx = rates[rates["date"] == "2026-10-30"].set_index("currency")["usd_per_unit"]
fx["USD"] = 1.0
book = usd_values(holdings, fx)
print(book.groupby("account_id")["usd_value"].sum().loc[["ACC0069", "ACC0072", "ACC0010", "ACC0023"]].round(2))
