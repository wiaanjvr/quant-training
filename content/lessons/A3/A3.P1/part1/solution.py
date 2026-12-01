# Screener v1, part 1: the universe table.
from pathlib import Path

import pandas as pd

COLUMNS = [
    "name", "sector", "currency", "price_date", "close", "market_cap_m",
    "pe", "pb", "ev_ebitda", "fcf_yield", "dividend_yield", "roe", "debt_to_equity",
]


def positive_ratio(numerator, denominator):
    """numerator / denominator where the denominator is positive; NaN where it is not, or is missing."""
    return (numerator / denominator).where(denominator > 0)


def latest_closes(prices):
    """Each ticker's close on the latest date for which it has one, indexed by ticker."""
    in_date_order = prices.sort_values(["ticker", "date"])
    return in_date_order.groupby("ticker").tail(1).set_index("ticker")[["date", "close"]]


def build_universe(folder, fiscal_year=2025):
    """The universe table: one row per security, multiples computed from statements and latest closes."""
    folder = Path(folder)
    securities = pd.read_csv(folder / "securities.csv")
    fundamentals = pd.read_csv(folder / "fundamentals.csv")
    prices = pd.read_csv(folder / "prices.csv", parse_dates=["date"])

    universe = securities.set_index("ticker")[["name", "sector", "currency"]].sort_index()
    # Align everything on the securities' tickers: a security with no statements or no prices keeps its
    # row with NaN, and rows for tickers that are not securities are ignored.
    statements = fundamentals[fundamentals["fiscal_year"] == fiscal_year].set_index("ticker").reindex(universe.index)
    latest = latest_closes(prices).reindex(universe.index)

    universe["price_date"] = latest["date"]
    universe["close"] = latest["close"]
    universe["market_cap_m"] = universe["close"] * statements["shares_m"]

    market_cap = universe["market_cap_m"]
    enterprise_value = market_cap + statements["total_debt_m"]  # no cash figure: gross debt, not net
    universe["pe"] = positive_ratio(market_cap, statements["net_income_m"])
    universe["pb"] = positive_ratio(market_cap, statements["total_equity_m"])
    universe["ev_ebitda"] = positive_ratio(enterprise_value, statements["ebitda_m"]).where(
        universe["sector"] != "Financials"
    )
    universe["fcf_yield"] = positive_ratio(statements["free_cash_flow_m"], market_cap)
    universe["dividend_yield"] = positive_ratio(statements["dividend_per_share"], universe["close"])
    universe["roe"] = positive_ratio(statements["net_income_m"], statements["total_equity_m"])
    universe["debt_to_equity"] = positive_ratio(statements["total_debt_m"], statements["total_equity_m"])

    universe.index.name = "ticker"
    return universe[COLUMNS]


universe = build_universe(".")
print(universe.shape)
print(universe[["sector", "pe", "pb", "ev_ebitda", "roe"]].head(8))
print("Undefined P/E:", list(universe.index[universe["pe"].isna()]))
