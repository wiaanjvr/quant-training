# Explore: Isobel's shares, a protective put and the bank's collar at expiry. Nothing here is graded.
import math

import matplotlib.pyplot as plt
import numpy as np

shares = 1_500_000
spot = 38.07                     # Halcyon Data, 10 August 2026, EUR
rate = 0.025135                  # two-year EUR zero rate, continuously compounded (C7.3)
years = 731 / 365                # 10 August 2026 to 10 August 2028
put_strike, put_premium = 32.0, 6.68     # the bank's two-year put
call_strike, call_premium = 48.0, 7.37   # the bank's two-year call

prices = np.linspace(0, 80, 161)         # possible prices in August 2028
PAYOFFS = {"call": lambda s, k: np.maximum(s - k, 0.0), "put": lambda s, k: np.maximum(k - s, 0.0)}

unhedged = prices
protected = prices + PAYOFFS["put"](prices, put_strike) - put_premium
collar = prices + PAYOFFS["put"](prices, put_strike) - PAYOFFS["call"](prices, call_strike) - put_premium + call_premium

for label, value in (("unhedged", unhedged), ("protective put", protected), ("collar", collar)):
    print(f"{label:15} worth EUR {shares * value.min():>13,.0f} to {shares * value.max():>13,.0f} at expiry (prices 0 to 80)")

fig, ax = plt.subplots()
for label, value in (("unhedged", unhedged), ("protective put", protected), ("collar", collar)):
    ax.plot(prices, shares * (value - spot) / 1e6, label=label)
ax.set_title("Profit at expiry on 1.5 million Halcyon shares, EUR millions")
ax.set_xlabel("Halcyon share price in August 2028, EUR")
ax.legend()
plt.show()
