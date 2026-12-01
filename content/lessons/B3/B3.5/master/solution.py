import numpy as np


def convertible_payoff(relative, coupon, barrier):
    """Offer A per 100: the coupon, plus 100 at or above the barrier or 100 R below it."""
    relative = np.asarray(relative, dtype=float)
    return coupon + np.where(relative >= barrier, 100.0, 100 * relative)


def protected_payoff(relative, participation, cap):
    """Offer B per 100: 100, plus a share of the rise, counted between 0 and the cap."""
    rise = np.clip(np.asarray(relative, dtype=float) - 1, 0.0, cap)
    return 100 + 100 * participation * rise


def summarise(payoff, m, s, years, n, rng):
    """Expected payoff (LOTUS by simulation), its annualised rate, the chance of a loss and the 5% quantile."""
    relatives = np.exp(rng.normal(m, s, n))
    payoffs = np.asarray(payoff(relatives), dtype=float)
    expected = float(payoffs.mean())
    return {
        "expected": expected,
        "annualised": (expected / 100) ** (1 / years) - 1,
        "p_loss": float((payoffs < 100).mean()),
        "p05": float(np.quantile(payoffs, 0.05)),
    }


rng = np.random.default_rng(20261201)
offer_a = summarise(lambda r: convertible_payoff(r, 11.0, 0.70), 0.06, 0.30, 1, 200_000, rng)
offer_b = summarise(lambda r: protected_payoff(r, 0.6, 0.30), 0.10, 0.24, 2, 200_000, rng)
for name, result in (("A, Verity Cloud note", offer_a), ("B, protected MWEI note", offer_b)):
    print(f"{name}: expected {result['expected']:.2f}, {result['annualised']:.2%} a year, "
          f"P(loss) {result['p_loss']:.1%}, 5% quantile {result['p05']:.1f}")
