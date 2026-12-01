import numpy as np
import pandas as pd

TRADING_DAYS = 252


def closes_table(feed):
    """One column per share, one row per date on which any share has a close."""
    rows = feed.copy()
    rows["date"] = pd.to_datetime(rows["date"])
    return rows.pivot(index="date", columns="ticker", values="close").sort_index()


def portfolio_volatility(feed, weights, method):
    """Annualised volatility of the daily returns of a portfolio held at constant weights."""
    if method not in ("fill", "drop"):
        raise ValueError(f"method must be 'fill' or 'drop', not {method!r}")
    table = closes_table(feed)
    assert abs(sum(weights.values()) - 1) < 1e-9, f"the weights add up to {sum(weights.values())}, not 1"
    absent = [ticker for ticker in weights if ticker not in table.columns]
    assert not absent, f"no closes in the feed for {absent}"

    holdings = pd.Series(weights, dtype=float)
    table = table[holdings.index]
    if method == "fill":
        table = table.ffill()               # forwards only: a share with no close yet stays missing
    else:
        table = table.dropna()              # the dates that remain may be days or weeks apart
    returns = table.pct_change(fill_method=None).dropna()   # a return only where every holding has one
    sleeve = returns @ holdings             # matrix product lines the weights up by ticker
    return float(sleeve.std() * np.sqrt(TRADING_DAYS))


def fill_audit(feed):
    """Every close the fill method makes up: date, ticker, close carried, and the date it came from."""
    table = closes_table(feed)
    filled = table.ffill()
    stamps = pd.DataFrame({ticker: table.index for ticker in table.columns}, index=table.index)
    carried_from = stamps.where(table.notna()).ffill()      # the date of the close being carried
    made_up = table.isna() & filled.notna()
    audit = pd.DataFrame(
        {
            "close": filled.where(made_up).stack(),
            "carried_from": carried_from.where(made_up).stack(),
        }
    )
    audit = audit.rename_axis(["date", "ticker"]).reset_index()
    return audit.sort_values(["date", "ticker"]).reset_index(drop=True)


def volatility_gap(feed, weights):
    """Both analysts' figures, and how far apart they are."""
    filled = portfolio_volatility(feed, weights, "fill")
    dropped = portfolio_volatility(feed, weights, "drop")
    return {"fill": filled, "drop": dropped, "relative_difference": dropped / filled - 1}


feed = pd.read_csv("lindqvist_sleeve_prices.csv")
weights = {"ASE": 0.29, "HLD": 0.16, "HRL": 0.12, "SBT": 0.17, "SLH": 0.26}
print({name: round(value, 4) for name, value in volatility_gap(feed, weights).items()})
audit = fill_audit(feed)
print(len(audit), "closes made up")
print(audit.head(3))
