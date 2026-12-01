# Explore: change the code, run, look at the output and the Variables panel.
# Nothing here is graded.
import numpy as np
import pandas as pd

feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
print("Empty closes in the long file:", int(feed["close"].isna().sum()))

# Pivoting makes every (date, ticker) pair without a row visible as NaN.
table = feed.pivot(index="date", columns="ticker", values="close")
print("Missing closes in the table:", int(table.isna().sum().sum()))
print(table.isna().sum().to_dict())

# One share, three treatments of its gaps, and the volatility each one produces.
ticker = "CFA"
prices = table[ticker]
treatments = {
    "drop": prices.dropna(),
    "ffill": prices.ffill(),
    "mean": prices.fillna(prices.mean()),
}
for name, series in treatments.items():
    volatility = series.pct_change(fill_method=None).std() * np.sqrt(252)
    print(f"{name:>12}: {len(series)} closes, annualised volatility {volatility:.4f}")
