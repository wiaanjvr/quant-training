import math


def combined_sd(a, sd_a, b, sd_b, rho):
    """Standard deviation of a X + b Y: Var = a^2 Var X + b^2 Var Y + 2ab rho sd_X sd_Y."""
    return math.sqrt(a**2 * sd_a**2 + b**2 * sd_b**2 + 2 * a * b * rho * sd_a * sd_b)


def diversification_benefit(a, sd_a, b, sd_b, rho):
    """How much less risk the two carry together than the sum of their separate standard deviations."""
    return a * sd_a + b * sd_b - combined_sd(a, sd_a, b, sd_b, rho)


print(f"Combined USD {combined_sd(3_000_000, 0.0051, 2_000_000, 0.0046, 0.72):,.0f}; "
      f"benefit USD {diversification_benefit(3_000_000, 0.0051, 2_000_000, 0.0046, 0.72):,.0f}")
