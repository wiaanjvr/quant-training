# Explore: the Verity Cloud note. Nothing here is graded.
import numpy as np

relatives = np.array([1.30, 1.10, 0.95, 0.78, 0.45])   # research's scenarios for Verity Cloud's price relative
probs = np.array([0.25, 0.35, 0.20, 0.12, 0.08])

coupon = 11.0      # paid whatever happens, per 100 of notional
barrier = 0.70     # below it, the holder takes the whole fall


def note_payoff(r):
    """Payoff at maturity per 100 of notional, for one price relative or an array of them."""
    r = np.asarray(r, dtype=float)
    return coupon + np.where(r >= barrier, 100.0, 100 * r)


expected_relative = (relatives * probs).sum()
expected_payoff = (note_payoff(relatives) * probs).sum()     # LOTUS: weigh each payoff by its probability
print(f"E[R] = {expected_relative:.4f}")
print(f"E[payoff] = {expected_payoff:.2f} per 100")
