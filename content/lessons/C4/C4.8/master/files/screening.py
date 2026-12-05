"""The research database's raw layer as pandas tables (C4.8). Prices are converted to US dollars."""
import sqlite3

import pandas as pd


def load(path="screening.db"):
    """Return (companies, filings, closes, fx).

    companies  one row per company, indexed by company_id
    filings    every filing and restatement, dates parsed
    closes     every close in US dollars: one row per date, one column per company_id
    fx         US dollars per unit of EUR, GBP, ZAR and USD (always 1) on every business day
    """
    connection = sqlite3.connect(path)
    try:
        companies = pd.read_sql("SELECT * FROM companies", connection, index_col="company_id",
                                parse_dates=["listed_on", "delisted_on"])
        filings = pd.read_sql("SELECT * FROM filings", connection, parse_dates=["period_end", "published_on"])
        prices = pd.read_sql("SELECT * FROM prices", connection, parse_dates=["date"])
        rates = pd.read_sql("SELECT * FROM fx_rates", connection, parse_dates=["date"])
    finally:
        connection.close()
    fx = rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    local = prices.pivot(index="date", columns="company_id", values="close").sort_index()
    currency = companies["listing_currency"].reindex(local.columns)
    closes = local * fx.reindex(local.index)[currency].to_numpy()
    return companies, filings, closes, fx


def month_ends(closes):
    """The last date with prices in each calendar month."""
    dates = closes.index.to_series()
    return pd.DatetimeIndex(dates.groupby(dates.dt.to_period("M")).max().to_numpy())
