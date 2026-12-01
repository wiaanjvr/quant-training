import numpy as np

RELATIVES = [1.30, 1.10, 0.95, 0.78, 0.45]   # strong, steady, flat, weak, slump
PROBS = [0.25, 0.35, 0.20, 0.12, 0.08]
COUPON, BARRIER = 11.0, 0.70


def expected_value(values, probs):
    """Expected value of a discrete random variable: each value weighted by its probability."""
    values, probs = np.asarray(values, dtype=float), np.asarray(probs, dtype=float)
    if values.shape != probs.shape:
        raise ValueError("values and probabilities must have the same length")
    if (probs < 0).any() or abs(probs.sum() - 1) > 1e-9:
        raise ValueError("probabilities must be non-negative and add up to 1")
    return float((values * probs).sum())


def note_payoff(relative, coupon, barrier):
    """Payoff per 100 of notional, for one price relative or an array of them."""
    relative = np.asarray(relative, dtype=float)
    return coupon + np.where(relative >= barrier, 100.0, 100 * relative)


def expected_payoff(relatives, probs, coupon, barrier):
    """Expected payoff per 100 under the scenarios: LOTUS, the payoffs weighted by the scenario probabilities."""
    return expected_value(note_payoff(relatives, coupon, barrier), probs)


def loss_probability(relatives, probs, coupon, barrier):
    """Probability that the note pays back less than 100."""
    losing = note_payoff(relatives, coupon, barrier) < 100
    return float(np.asarray(probs, dtype=float)[losing].sum())


expected_r = expected_value(RELATIVES, PROBS)
mean_payoff = expected_payoff(RELATIVES, PROBS, COUPON, BARRIER)
print(f"E[R] = {expected_r:.4f}")
print(f"E[payoff] = {mean_payoff:.2f}; payoff at E[R] = {float(note_payoff(expected_r, COUPON, BARRIER)):.2f}")
print(f"P(loss) = {loss_probability(RELATIVES, PROBS, COUPON, BARRIER):.2f}")
print(f"Expected redemption on USD 2,000,000: USD {2_000_000 / 100 * mean_payoff:,.0f}")
