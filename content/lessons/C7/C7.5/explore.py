# Explore: the rand forward, and whether it forecasts anything. Nothing here is graded.
import math

import pandas as pd

fx = pd.read_csv("fx_rates.csv")
curves = pd.read_csv("yield_curves.csv")
rand_per_dollar = 1 / fx[fx["currency"] == "ZAR"].set_index("date")["usd_per_unit"]
money_market = curves[curves["tenor"].isin(["3M", "6M"])].pivot_table(index=["date", "currency"], columns="tenor", values="yield")

months = 6                       # the forward's term
tenor = f"{months}M"


def forward(date, delivery):
    """Covered interest parity on government money-market yields: rand ACT/365, dollar ACT/360."""
    days = (pd.Timestamp(delivery) - pd.Timestamp(date)).days
    r_zar, r_usd = money_market.loc[(date, "ZAR"), tenor], money_market.loc[(date, "USD"), tenor]
    return rand_per_dollar[date] * (1 + r_zar * days / 365) / (1 + r_usd * days / 360)


today = "2026-10-30"
print(f"spot {rand_per_dollar[today]:.4f}; {months}-month forward {forward(today, '2027-04-30' if months == 6 else '2027-01-29'):.4f}")

# Each month end: the forward then, against the spot when it was delivered
dates = list(rand_per_dollar.index)
month_ends = pd.Series(dates, index=pd.to_datetime(dates)).groupby(pd.Grouper(freq="ME")).last()
above = total = 0
for start in month_ends:
    later = [d for d in dates if pd.Timestamp(d) >= pd.Timestamp(start) + pd.DateOffset(months=months)]
    if not later:
        break
    total += 1
    above += forward(start, later[0]) > rand_per_dollar[later[0]]
print(f"the forward was above the later spot in {above} of {total} months")
