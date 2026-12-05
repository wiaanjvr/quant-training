import pandas as pd


def rebalance_turnover(navs, targets, dates):
    """Turnover at each rebalance after the first: the sum of |target - drifted weight| at that close."""
    weights = pd.Series(targets, dtype=float)
    out = {}
    for previous, current in zip(dates[:-1], dates[1:]):
        grown = weights * navs.loc[current, weights.index] / navs.loc[previous, weights.index]
        drifted = grown / grown.sum()
        out[current] = (weights - drifted).abs().sum()
    return pd.Series(out, dtype=float)


funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
navs = funds.pivot(index="date", columns="fund_id", values="nav")
quarter_ends = navs.index.to_series().groupby(navs.index.to_period("Q")).max()
dates = list(quarter_ends[(quarter_ends >= "2023-12-01") & (quarter_ends <= "2026-09-30")])
turnover = rebalance_turnover(navs, {"MWEI": 0.6, "SGBE": 0.4}, dates)
print(turnover.round(4))
print(f"Largest: {turnover.max():.4f} on {turnover.idxmax().date()}")
