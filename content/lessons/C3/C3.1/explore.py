# Explore: change the inputs, run, and compare the two valuations. Nothing here is graded.
import numpy as np

last_dividend = 3.3283   # USD per share: Eastmere Water's FY2025 dividend, paid in April 2026
rate = 0.07              # Tobias's required return, a decimal
growth = 0.03            # dividend growth, every year, for ever

# 1. The long way: discount 200 years of dividends one by one, all at once with NumPy.
years = np.arange(1, 201)
dividends = last_dividend * (1 + growth) ** years
discounted = dividends / (1 + rate) ** years
print("Sum of 200 years of discounted dividends:", round(discounted.sum(), 2))

# 2. The short way: the Gordon growth model. The numerator is NEXT year's dividend.
gordon = last_dividend * (1 + growth) / (rate - growth)
print("Gordon value:", round(gordon, 2))

# 3. Where does the value come from?
print("Share of the Gordon value from years 1 to 10:", round(discounted[:10].sum() / gordon, 3))
print("Share from years 1 to 50:", round(discounted[:50].sum() / gordon, 3))
