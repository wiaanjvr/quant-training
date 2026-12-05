import pandas as pd


def returns_by_regime(nav, labels):
    """Mean daily return times 252 on the days with each regime label (each return labelled by its own date)."""
    returns = nav.sort_index().pct_change().dropna()
    return (returns.groupby(labels.reindex(returns.index)).mean() * 252).sort_index()


funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
sgbe = funds[funds["fund_id"] == "SGBE"].set_index("date")["nav"]
labels = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
print(returns_by_regime(sgbe, labels).round(4))
