# Explore: the 1.5% gilt of 2046 under a parallel shock to its yield. Nothing here is graded.
import matplotlib.pyplot as plt
import numpy as np

m = 2                                            # coupons a year
w = 108 / 184                                    # fraction of the current coupon period still to run
times = (w + np.arange(40)) / m                  # years to each of the 40 remaining payments
flows = np.full(40, 100 * 0.015 / m)
flows[-1] += 100                                 # per 100 of face
y0 = 0.036616                                    # the yield its price implies (lesson B2.1)

price = lambda y: (flows * (1 + y / m) ** (-m * times)).sum()
slope = lambda y: -(times * flows * (1 + y / m) ** (-m * times - 1)).sum()                       # chain rule
curvature = lambda y: (times * (times + 1 / m) * flows * (1 + y / m) ** (-m * times - 2)).sum()  # and again
second_difference = lambda f, x, h: (f(x + h) - 2 * f(x) + f(x - h)) / h**2

duration, convexity = -slope(y0) / price(y0), curvature(y0) / price(y0)
print(f"Price {price(y0):.4f}, modified duration {duration:.2f}, convexity {convexity:.1f}")

shock = 0.01
exact = price(y0 + shock) / price(y0) - 1
first = -duration * shock
second = first + 0.5 * convexity * shock**2
print(f"Shock {shock:+.2%}: repriced {exact:+.4%}, first order {first:+.4%} (error {first - exact:+.2e}), "
      f"second order {second:+.4%} (error {second - exact:+.2e})")
