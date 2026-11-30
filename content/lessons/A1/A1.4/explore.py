# Explore: change values, run, look at the output and the Variables panel.
# Nothing here is graded.

prices = [100, 104, 112, 108, 96, 91, 99, 107, 118, 111, 103, 109]   # HLX, 12 month-end prices

peak = prices[0]     # running maximum: the highest price so far
worst = 0.0          # worst so far: the deepest drawdown seen

for month, price in enumerate(prices, start=1):
    if price > peak:
        peak = price
    drawdown = price / peak - 1
    if drawdown < worst:
        worst = drawdown
    print(month, price, peak, round(drawdown, 4))

print("Maximum drawdown:", round(worst, 4))
