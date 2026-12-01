import math
import statistics

# 30 October 2026, from fund_prices.csv: (NAV, market price). Open-ended funds have no market price.
last_day = {
    "MWEI": (59.3915, 59.3639),   # ETF, USD
    "MWEF": (21.0826, None),      # open-ended fund, USD
    "CPIT": (1.3793, 1.2710),     # investment trust, GBP
}

# Nine closing levels, 20 to 30 October 2026: MWEI's NAV and the index it tracks.
mwei = [58.5774, 58.7489, 58.5843, 58.4765, 58.7097, 58.816, 59.1474, 59.6677, 59.3915]
index = [1123.8, 1127.07, 1124.06, 1122.09, 1126.54, 1128.65, 1135.13, 1145.13, 1139.57]

amount = 1_000_000   # USD
gross = 0.06         # an assumed gross return a year, for illustration only
years = 30

for fund, (nav, price) in last_day.items():
    print(f"{fund}: NAV {nav}, market price {price}")

mwei_return = mwei[-1] / mwei[0] - 1
index_return = index[-1] / index[0] - 1
print(f"Over these days MWEI returned {mwei_return:.4%} and the index {index_return:.4%}")
