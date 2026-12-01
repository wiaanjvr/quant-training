# Explore: change the code, run, look at the output and the Variables panel.
# Nothing here is graded.
import numpy as np
import pandas as pd

prices = pd.read_csv("prices.csv", parse_dates=["date"])
print("Long:", prices.shape)

# Long to wide: one row per date, one column per company.
wide = prices.pivot(index="date", columns="ticker", values="close")
print("Wide:", wide.shape)

# Daily to monthly: the last close of each calendar month, then month-end to month-end returns.
tickers = ["ALD", "HLD", "NGB"]
month_end = wide[tickers].resample("ME").last()
monthly = month_end.pct_change(fill_method=None).iloc[1:]
print(monthly.loc["2024-01":"2024-06"].round(4))

# Daily returns and a rolling volatility, annualised with the square root of 252.
daily = wide[tickers].pct_change(fill_method=None).iloc[1:]
window = 21
vol = daily.rolling(window).std() * np.sqrt(252)
print("Latest annualised volatility:", vol.iloc[-1].round(4).to_dict())
print("Dates without a figure at the start:", int(vol["ALD"].isna().sum()))
