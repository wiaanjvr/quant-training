# Explore: ten years of income, discounted, integrated four ways. Nothing here is graded.
import numpy as np
from scipy.integrate import quad

f = lambda t: 120_000 * np.exp(-0.04 * t)          # GBP 120,000 a year, discounted at 4% continuously
exact = 120_000 * (1 - np.exp(-0.4)) / 0.04         # the antiderivative: fundamental theorem
years = 10

n = 10                                              # slices
h = years / n
x = np.linspace(0, years, n + 1)
y = f(x)
left = h * y[:-1].sum()
trapezoid = h * (y.sum() - (y[0] + y[-1]) / 2)
simpson = h / 3 * (y[0] + y[-1] + 4 * y[1:-1:2].sum() + 2 * y[2:-1:2].sum())
adaptive, estimate = quad(f, 0, years)

print(f"Exact present value: GBP {exact:,.4f}")
for name, value in [("left sum", left), ("trapezoid", trapezoid), ("Simpson", simpson), ("quad", adaptive)]:
    print(f"{name:>10}: GBP {value:,.4f}   error {abs(value - exact):.2e}")

# A week of a cash account: rates published on business days 0 to 4 and the next Monday, day 7.
days = np.array([0, 1, 2, 3, 4, 7])
published = np.array([0.040, 0.040, 0.041, 0.041, 0.042, 0.045])
