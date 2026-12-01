"""Pellow Instruments (PLW), GBP: one year of unadjusted closes with a 2-for-1 split and three dividends."""
import numpy as np, pandas as pd
rng = np.random.default_rng(20261102)
dates = pd.bdate_range("2025-10-30", "2026-10-30")
split_day = pd.Timestamp("2026-06-15")
dividends = {pd.Timestamp("2025-11-20"): 0.21, pd.Timestamp("2026-05-21"): 0.34, pd.Timestamp("2026-10-08"): 0.12}
value = 23.40  # pre-split terms
closes = []
for i, d in enumerate(dates):
    if i:
        value *= np.exp(0.10 / 252 + 0.24 / np.sqrt(252) * rng.standard_t(5) * np.sqrt(3 / 5))
        if d in dividends:  # the price drops by about the dividend on the ex-date (pre-split terms)
            value -= dividends[d] * (2 if d > split_day else 1)
    shown = value / 2 if d >= split_day else value
    closes.append((d.strftime("%Y-%m-%d"), f"{shown:.2f}"))
with open("pellow_prices.csv", "w") as f:
    f.write("date,close\n")
    for d, c in closes:
        f.write(f"{d},{c}\n")
with open("pellow_actions.csv", "w") as f:
    f.write("ex_date,action,value\n")
    rows = [(d.strftime("%Y-%m-%d"), "dividend", f"{v:.2f}") for d, v in dividends.items()] + [("2026-06-15", "split", "2")]
    for row in sorted(rows):
        f.write(",".join(row) + "\n")
p = dict(closes)
print(len(closes), closes[0], closes[-1], p["2026-06-12"], p["2026-06-15"])
