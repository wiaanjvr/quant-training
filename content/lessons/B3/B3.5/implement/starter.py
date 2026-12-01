import numpy as np

RELATIVES = [1.30, 1.10, 0.95, 0.78, 0.45]   # strong, steady, flat, weak, slump
PROBS = [0.25, 0.35, 0.20, 0.12, 0.08]
COUPON, BARRIER = 11.0, 0.70


def expected_value(values, probs):
    """Expected value of a discrete random variable."""
    ...


def note_payoff(relative, coupon, barrier):
    """Payoff per 100 of notional, for one price relative or an array of them."""
    ...


def expected_payoff(relatives, probs, coupon, barrier):
    """Expected payoff per 100 under the scenarios."""
    ...


def loss_probability(relatives, probs, coupon, barrier):
    """Probability that the note pays back less than 100."""
    ...
