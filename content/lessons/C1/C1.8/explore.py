# The Larchmont Brent Oil Fund's futures curve on 2 April 2025 (fictional contracts), USD per barrel.
curve = {"2025-04": 45.96, "2025-05": 47.06, "2025-06": 48.10}

# Brent prices at which to read payoffs, USD per barrel.
spots = [40.0, 45.0, 50.0, 55.0, 60.0]

# Gold (commodities.csv) and KGLD's NAV (fund_prices.csv), USD, on 2 April 2025 and 2 April 2026.
gold_start, gold_end = 1640.70, 1827.42
kgld_start, kgld_end = 32.6871, 36.3130

expiring, following = sorted(curve)[0], sorted(curve)[1]
print(f"On 2 April 2025 the fund rolls from {expiring} into {following}.")

gold_return = gold_end / gold_start - 1
print(f"Gold over the year: {gold_return:+.2%}")
