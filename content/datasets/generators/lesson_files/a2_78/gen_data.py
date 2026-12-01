"""One-off generator for the A2.7 support files (deterministic)."""
import datetime as dt
import math
import random
import sys
from pathlib import Path

OUT = Path(sys.argv[1])
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 2718
OUT.mkdir(parents=True, exist_ok=True)

START = {"HLX": 84.20, "ORB": 51.75, "VHG": 23.40}
SIZES = [25, 50, 100, 100, 100, 200, 200, 300, 500, 750, 1000, 1500]
HOLIDAYS = {dt.date(2015, 12, 25), dt.date(2015, 1, 1)}


def weekdays(first, last):
    day = first
    while day <= last:
        if day.weekday() < 5 and day not in HOLIDAYS:
            yield day
        day += dt.timedelta(days=1)


def tick_rows(days, per_day, rng, prices, tick_vol=0.0006, gap_vol=0.008):
    """Rows (timestamp, ticker, price, size) in time order, tickers interleaved."""
    for day in days:
        events = []
        for ticker in START:
            prices[ticker] *= math.exp(rng.gauss(0.0002, gap_vol))      # overnight gap
            seconds = sorted(rng.sample(range(9 * 3600 + 30 * 60, 16 * 3600), per_day))
            for second in seconds:
                events.append((second, ticker))
        events.sort()
        for second, ticker in events:
            prices[ticker] *= math.exp(rng.gauss(0.0, tick_vol))
            stamp = f"{day.isoformat()}T{second // 3600:02d}:{second % 3600 // 60:02d}:{second % 60:02d}"
            yield stamp, ticker, f"{prices[ticker]:.2f}", rng.choice(SIZES)


def write_ticks(path, rows):
    with open(path, "w", newline="") as handle:
        handle.write("timestamp,ticker,price,size\n")
        for row in rows:
            handle.write(",".join(str(item) for item in row) + "\n")


# 1. Implement / Explore sample: five trading days, three tickers.
rng = random.Random(2015)
prices = dict(START)
sample_days = list(weekdays(dt.date(2015, 1, 2), dt.date(2015, 1, 8)))
write_ticks(OUT / "ticks_sample.csv", tick_rows(sample_days, 300, rng, prices))

# 2. Apply: three monthly files, contiguous.
rng = random.Random(201510)
prices = {"HLX": 91.40, "ORB": 47.10, "VHG": 27.85}
for year, month, last in [(2015, 10, 31), (2015, 11, 30), (2015, 12, 31)]:
    days = list(weekdays(dt.date(year, month, 1), dt.date(year, month, last)))
    write_ticks(OUT / f"ticks_{year}_{month:02d}.csv", tick_rows(days, 40, rng, prices, tick_vol=0.0016, gap_vol=0.009))

# 3. Master: ten years of daily closes from two vendors, each with gaps.
rng = random.Random(SEED)
days = list(weekdays(dt.date(2015, 1, 2), dt.date(2024, 12, 31)))
close = 84.20
closes = []
for index, day in enumerate(days):
    if dt.date(2020, 2, 20) <= day <= dt.date(2020, 3, 18):
        drift, vol = -0.019, 0.030          # the sell-off
    elif dt.date(2020, 3, 19) <= day <= dt.date(2020, 5, 29):
        drift, vol = 0.0045, 0.022          # the rebound
    else:
        drift, vol = 0.00033, 0.0105
    if index:
        close *= math.exp(rng.gauss(drift, vol))
    closes.append((day, round(close, 2)))

# The primary vendor's feed failed for a week at the worst of the sell-off.
outage = {day for day, _ in closes if dt.date(2020, 3, 12) <= day <= dt.date(2020, 3, 20)}
primary, backup = [], []
for day, value in closes:
    roll = rng.random()
    in_primary = roll >= 0.03 and day not in outage
    in_backup = day in outage or not (0.02 <= roll < 0.03 or 0.50 <= roll < 0.55)   # some days are missing from both
    if in_primary:
        primary.append((day, value))
    if in_backup:
        other = value
        if day not in outage and rng.random() < 0.10:
            other = round(value + rng.choice([-0.05, -0.03, -0.02, -0.01, 0.01, 0.02, 0.03, 0.05]), 2)
        backup.append((day, other))

for name, rows in [("closes_primary.csv", primary), ("closes_backup.csv", backup)]:
    with open(OUT / name, "w", newline="") as handle:
        handle.write("date,close\n")
        for day, value in rows:
            handle.write(f"{day.isoformat()},{value:.2f}\n")

print(len(days), len(primary), len(backup), len({d for d, _ in primary} | {d for d, _ in backup}))
