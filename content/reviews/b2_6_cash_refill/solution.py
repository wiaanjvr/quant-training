import math


def annual_cost(q, spending, fee, rate):
    """Fees on spending / q top-ups a year plus the return missed on an average balance of q / 2."""
    return fee * spending / q + rate * q / 2


def cost_slope(q, spending, fee, rate):
    """d(annual_cost)/dq = -fee spending / q^2 + rate / 2; the second derivative 2 fee spending / q^3 is positive."""
    return -fee * spending / q**2 + rate / 2


def best_top_up(spending, fee, rate):
    """First-order condition: fee spending / q^2 = rate / 2, so q = sqrt(2 fee spending / rate)."""
    return math.sqrt(2 * fee * spending / rate)


q = best_top_up(240_000, 150, 0.05)
print(f"Top up EUR {q:,.0f} at a time, {240_000 / q:.1f} times a year, costing EUR {annual_cost(q, 240_000, 150, 0.05):,.2f}")
