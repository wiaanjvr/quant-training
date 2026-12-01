import math

# Kestrel Capital (KSC), USD: the visible book at 15:00 on 30 October 2026, best levels first.
# Each level is (price, quantity waiting at that price).
bids = [(164.80, 120), (164.65, 150), (164.50, 200), (164.30, 180), (164.10, 250),
        (163.90, 300), (163.60, 220), (163.30, 350), (162.90, 280), (162.40, 400)]
asks = [(165.00, 100), (165.15, 160), (165.30, 200), (165.50, 150), (165.70, 260),
        (165.95, 300), (166.20, 240), (166.60, 380), (167.00, 300), (167.50, 420)]
tick = 0.01

best_bid, best_ask = bids[0][0], asks[0][0]
mid = (best_bid + best_ask) / 2
print(f"mid {mid:.3f}, spread {(best_ask - best_bid) / mid * 10_000:.1f} bps")
print("spread in ticks:", (best_ask - best_bid) / tick)

# Selling 250 shares by hand: all 120 at the best bid, then 130 of the 150 at the next level.
average_250 = (120 * 164.80 + 130 * 164.65) / 250
print(f"250 shares average {average_250:.4f}, {(mid - average_250) / mid * 10_000:.1f} bps below the mid")

# Liquidity: the Nakamuras' holding against Kestrel's average daily volume over 20 business days.
holding = 39_700
adv = 4_389.2
daily_vol = 0.022  # Ingrid's figure: the standard deviation of daily returns, as a decimal
print(f"the holding is {holding / adv:.2f} times average daily volume")
print("shares in the visible bids:", sum(quantity for price, quantity in bids))
