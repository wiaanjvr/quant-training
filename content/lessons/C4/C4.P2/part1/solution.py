import pandas as pd

from pit import book_to_market, market_cap, momentum, monthly_returns, profitability, six_portfolios, volatility
from screening import load


def high_minus_low(six):
    """Half the two high portfolios minus half the two low ones."""
    return (six["SH"] + six["BH"]) / 2 - (six["SL"] + six["BL"]) / 2


def factor_library(closes, filings, companies, fx, bills):
    """The firm's six monthly factors and the risk-free rate, point in time, dated by the month earned."""
    returns = monthly_returns(closes)
    caps = market_cap(closes, filings)
    ends = caps.index
    value = six_portfolios(book_to_market(closes, filings, companies, fx), caps, returns)
    library = pd.DataFrame({
        "SMB": (value["SL"] + value["SM"] + value["SH"]) / 3 - (value["BL"] + value["BM"] + value["BH"]) / 3,
        "HML": high_minus_low(value),
        "MOM": high_minus_low(six_portfolios(momentum(closes.loc[ends]), caps, returns)),
        "QUAL": high_minus_low(six_portfolios(profitability(closes, filings), caps, returns)),
        "LOWVOL": -high_minus_low(six_portfolios(volatility(returns).reindex(ends), caps, returns)),
    })
    market = {}
    for formation, earned in zip(ends[:-1], ends[1:]):
        weights = caps.loc[formation].dropna()
        r = returns.loc[earned].reindex(weights.index)
        market[earned] = (r * weights).sum() / weights.sum() if len(weights) else float("nan")
    yields = bills.set_index("date")["yield_3m"].sort_index()
    rf = pd.Series(yields.shift(1).to_numpy() / 12, index=yields.index)
    library["RF"] = rf.reindex(library.index)
    library["MKT_RF"] = pd.Series(market).reindex(library.index) - library["RF"]
    library = library[["MKT_RF", "SMB", "HML", "MOM", "QUAL", "LOWVOL", "RF"]]
    first = library[["MKT_RF", "SMB", "HML"]].notna().all(axis=1).idxmax()
    return library.loc[first:].rename_axis("date")


companies, filings, closes, fx = load()
bills = pd.read_csv("usd_bills_monthly.csv", parse_dates=["date"])
library = factor_library(closes, filings, companies, fx, bills)
firm = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
print(f"{len(library)} months from {library.index[0].date()}; largest difference from the firm's file: "
      f"{(library - firm).abs().max().max():.1e}")
print((12 * library.mean()).round(4))
