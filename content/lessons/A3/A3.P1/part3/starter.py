# Screener v1, part 3: the screen.
# Write screen and plot_scores to Tobias's specification, below the reference solutions to parts 1 and 2.
from pathlib import Path

import matplotlib.pyplot as plt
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


def sector_zscores(universe, columns, limits=(0.05, 0.95)):
    """Each column winsorised across the universe, then standardised within each sector.

    Returns a DataFrame with the universe's index and one float column per name in `columns`. NaN stays
    NaN and takes no part in any quantile, mean or standard deviation; a sector with no spread gives NaN.
    """
    values = universe[list(columns)].astype(float)
    # Quantiles skip NaN; clip(axis=1) applies each column's own bounds.
    clipped = values.clip(lower=values.quantile(limits[0]), upper=values.quantile(limits[1]), axis=1)
    by_sector = clipped.groupby(universe["sector"])
    spread = by_sector.transform("std")
    zscores = (clipped - by_sector.transform("mean")) / spread
    # One defined value gives a NaN spread; identical values a spread of exactly zero, while their mean can
    # be off in the last digit, which would make (x - mean) / 0 an infinity. Neither can measure anyone.
    return zscores.where(spread > 0)



universe = build_universe(".")
print(universe.shape, "universe table")

# ---- Part 3: your work starts here -------------------------------------------------
