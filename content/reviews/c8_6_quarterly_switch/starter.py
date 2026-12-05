import pandas as pd

# Dev's quarterly switch: write rebalance_turnover(navs, targets, dates), then print the turnover at each rebalance.
funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
navs = funds.pivot(index="date", columns="fund_id", values="nav")
quarter_ends = navs.index.to_series().groupby(navs.index.to_period("Q")).max()
dates = list(quarter_ends[(quarter_ends >= "2023-12-01") & (quarter_ends <= "2026-09-30")])
