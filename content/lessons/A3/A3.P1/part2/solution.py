# Screener v1, part 2: sector-relative scores.
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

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
print(sector_zscores(universe, ["pe", "roe"]).head(8))


# ---- Tests ------------------------------------------------------------------------------------------


def tiny_universe(sectors, values):
    """A universe with just the columns sector_zscores needs, tickers T0, T1, ..."""
    tickers = pd.Index([f"T{i}" for i in range(len(values))], name="ticker")
    return pd.DataFrame({"sector": sectors, "pe": values}, index=tickers)


def test_each_company_is_measured_against_its_own_sector():
    # Same shape in two sectors at different levels: identical z-scores, which the universe as a whole
    # would not give. limits=(0, 1) clips nothing.
    universe = tiny_universe(["Tech", "Tech", "Tech", "Util", "Util", "Util"], [20.0, 30.0, 40.0, 10.0, 20.0, 30.0])
    scores = sector_zscores(universe, ["pe"], limits=(0.0, 1.0))
    assert list(scores["pe"]) == pytest.approx([-1.0, 0.0, 1.0, -1.0, 0.0, 1.0])


def test_an_extreme_value_is_clipped_before_standardising():
    # 21 values: the 95th percentile is exactly the second highest, 19.0, so the extreme counts as 19.0
    # however extreme it is, and the other companies' z-scores cannot move.
    sectors = ["Tech"] * 21
    moderate = sector_zscores(tiny_universe(sectors, [float(v) for v in range(20)] + [1_000.0]), ["pe"])
    absurd = sector_zscores(tiny_universe(sectors, [float(v) for v in range(20)] + [1_000_000.0]), ["pe"])
    assert list(moderate["pe"]) == pytest.approx(list(absurd["pe"]))
    assert moderate.loc["T20", "pe"] == pytest.approx(moderate.loc["T19", "pe"])


def test_undefined_values_stay_undefined_and_do_not_count():
    universe = tiny_universe(["Tech"] * 4, [10.0, 20.0, 30.0, np.nan])
    scores = sector_zscores(universe, ["pe"], limits=(0.0, 1.0))
    assert np.isnan(scores.loc["T3", "pe"])
    assert list(scores["pe"].iloc[:3]) == pytest.approx([-1.0, 0.0, 1.0])
