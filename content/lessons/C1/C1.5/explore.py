# A gilt-style bond: a 4% coupon paid twice a year, priced per 100 of face value on a coupon date.
coupon_rate = 0.04
per_year = 2


def price(years, ytm):
    """Price per 100 with years to maturity at a yield ytm, compounded per_year times a year."""
    n = round(years * per_year)
    coupon = 100 * coupon_rate / per_year
    value = 100 / (1 + ytm / per_year) ** n
    for k in range(1, n + 1):
        value += coupon / (1 + ytm / per_year) ** k
    return value


for years in (2, 10, 30):
    print(f"{years:>2} years: {price(years, 0.04):8.4f} at 4%, {price(years, 0.05):8.4f} at 5%")

# Bisection: the yield at which the 10-year bond is worth `target`.
target = 92.21
low, high = 0.0, 1.0
tolerance = 1e-6
steps = 0
while high - low > tolerance:
    mid = (low + high) / 2
    if price(10, mid) > target:
        low = mid   # still worth more than the target: the yield must be higher
    else:
        high = mid
    steps += 1
found = (low + high) / 2
print(f"a price of {target} is a yield of {found:.6f}, found in {steps} steps")
