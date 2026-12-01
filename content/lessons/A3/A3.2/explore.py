# Explore: change the code, run, and look at the output and the Variables panel.
# Nothing here is graded.
import csv
import time

import numpy as np

with open("prices.csv", encoding="utf-8", newline="") as handle:
    rows = list(csv.DictReader(handle))
tickers = sorted({row["ticker"] for row in rows})
dates = sorted({row["date"] for row in rows})
closes = np.array([row["close"] for row in rows], dtype=float).reshape(len(dates), len(tickers))
returns = closes[1:] / closes[:-1] - 1
print("closes", closes.shape, "| returns", returns.shape)

# From Tobias's notebook: every ticker's growth of 100 since the first day, one price at a time.
start = time.perf_counter()
loop_growth = np.zeros(closes.shape)
for t in range(closes.shape[0]):
    for j in range(closes.shape[1]):
        loop_growth[t, j] = 100 * closes[t, j] / closes[0, j]
loop_seconds = time.perf_counter() - start

print(f"Loop: {loop_seconds:.4f} seconds")
print("ALD's growth of 100 on the last day:", round(loop_growth[-1, tickers.index("ALD")], 2))
