import pandas as pd


def to_wide(prices):
    """Closing prices with one row per date (a sorted DatetimeIndex named date) and one column per ticker."""
    frame = prices.copy()                          # the caller's table is left as it was
    frame["date"] = pd.to_datetime(frame["date"])
    # pivot refuses a duplicated (date, ticker) pair; pivot_table would quietly average it
    wide = frame.pivot(index="date", columns="ticker", values="close")
    return wide.sort_index()


def month_end_prices(wide):
    """The last close of every calendar month, labelled with the calendar month-end."""
    return wide.resample("ME").last()


def monthly_returns(month_end):
    """Simple returns from one month-end to the next, as decimals. The first month is dropped."""
    # fill_method=None: a missing price gives a missing return, not an invented 0.0
    returns = month_end.pct_change(fill_method=None)
    return returns.iloc[1:]


def to_long(returns):
    """One row per month and ticker: columns month, ticker, monthly_return, sorted by month then ticker."""
    long = returns.reset_index().melt(id_vars="date", var_name="ticker", value_name="monthly_return")
    long = long.rename(columns={"date": "month"})
    return long.sort_values(["month", "ticker"]).reset_index(drop=True)


# Try the chain here. Run executes this file; Submit assesses the functions.
prices = pd.read_csv("prices.csv")
wide = to_wide(prices)
month_end = month_end_prices(wide)
returns = monthly_returns(month_end)
report = to_long(returns)
print(wide.shape, month_end.shape, returns.shape, report.shape)
print(returns.loc["2024-03-31", ["ALD", "HLD", "QWL"]])
