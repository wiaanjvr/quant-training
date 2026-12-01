# Explore: the Ashworths' ten-year deposit at every compounding frequency. Nothing here is graded.
import matplotlib.pyplot as plt
import numpy as np

V0, rate, years = 1_000_000, 0.04, 10

value_naive = lambda r, m: V0 * (1 + r / m) ** (m * years)              # the formula as written
value_stable = lambda r, m: V0 * np.exp(m * years * np.log1p(r / m))   # the same function, computed carefully

frequencies = np.array([1, 2, 4, 12, 52, 365, 8_760, 525_600, 31_536_000])   # yearly ... every second
limit = V0 * np.exp(rate * years)                                            # continuous compounding

for m, naive, stable in zip(frequencies, value_naive(rate, frequencies), value_stable(rate, frequencies)):
    print(f"m = {m:>12,}   naive {naive:>17,.4f}   stable {stable:>17,.4f}")
print(f"continuous limit {limit:>49,.4f}")
