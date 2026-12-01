import pandas as pd


def usd_closes(prices, fx, securities):
    """Daily closes converted to US dollars: one row per business day, one column per ticker."""
    closes = prices.copy()
    closes["date"] = pd.to_datetime(closes["date"])
    wide = closes.pivot(index="date", columns="ticker", values="close").sort_index()

    rates = fx.copy()
    rates["date"] = pd.to_datetime(rates["date"])
    per_currency = rates.pivot(index="date", columns="currency", values="usd_per_unit")
    per_currency["USD"] = 1.0                      # no rows for USD: a dollar is a dollar

    # one rate column per ticker, picked by the ticker's listing currency, then aligned on the dates
    currency = securities.set_index("ticker")["currency"]
    per_ticker = per_currency[currency[wide.columns].to_list()]
    per_ticker.columns = wide.columns
    return wide * per_ticker.reindex(wide.index)


def usd_monthly_returns(prices, fx, securities):
    """Month-end to month-end returns in US dollars, labelled with calendar month-ends; first month dropped."""
    month_end = usd_closes(prices, fx, securities).resample("ME").last()
    return month_end.pct_change(fill_method=None).iloc[1:]


def calendar_year_returns(monthly):
    """Each calendar year's compounded return; NaN for a year with a missing month."""
    years = monthly.index.year
    growth = (1 + monthly).groupby(years).prod()      # prod skips NaN, so...
    gaps = monthly.isna().groupby(years).any()        # ...remember where a month was missing
    yearly = (growth - 1).mask(gaps)
    yearly.index = yearly.index.astype(int)
    return yearly


prices = pd.read_csv("prices.csv")
fx = pd.read_csv("fx_rates.csv")
securities = pd.read_csv("securities.csv")
monthly = usd_monthly_returns(prices, fx, securities)
print(calendar_year_returns(monthly)[["ALD", "AMM", "DNP", "HLD"]].round(4))
