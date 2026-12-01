import numpy as np

SENSITIVITY, FALSE_POSITIVE_RATE, BASE_RATE = 0.75, 0.08, 0.02


def simulate_screen(n, base_rate, sensitivity, false_positive_rate, rng):
    """(misstated, flagged) for n simulated companies: the truth first, then the screen given the truth."""
    misstated = rng.random(n) < base_rate
    chance = np.where(misstated, sensitivity, false_positive_rate)
    flagged = rng.random(n) < chance
    return misstated, flagged


def precision(misstated, flagged):
    """Share of flagged companies that are misstated."""
    if not flagged.any():
        raise ValueError("nothing was flagged, so there is nothing to condition on")
    return float(misstated[flagged].mean())


def expected_flags(companies, base_rate, sensitivity, false_positive_rate):
    """(true_flags, false_alarms): expected flags on misstated and on sound companies."""
    return companies * base_rate * sensitivity, companies * (1 - base_rate) * false_positive_rate


def break_even_prior(sensitivity, false_positive_rate):
    """Base rate at which a flag makes misstatement exactly as likely as not: prior odds of 1 / LR."""
    prior_odds = false_positive_rate / sensitivity
    return prior_odds / (1 + prior_odds)


rng = np.random.default_rng(20261201)
misstated, flagged = simulate_screen(400_000, BASE_RATE, SENSITIVITY, FALSE_POSITIVE_RATE, rng)
bayes = SENSITIVITY * BASE_RATE / (SENSITIVITY * BASE_RATE + FALSE_POSITIVE_RATE * (1 - BASE_RATE))
print(f"Simulated precision {precision(misstated, flagged):.4f}; Bayes' theorem {bayes:.4f}")
true_flags, false_alarms = expected_flags(60, BASE_RATE, SENSITIVITY, FALSE_POSITIVE_RATE)
print(f"Sixty companies: {true_flags + false_alarms:.1f} flags expected, {true_flags:.1f} of them real")
print(f"A flag is more likely right than wrong only above a base rate of {break_even_prior(SENSITIVITY, FALSE_POSITIVE_RATE):.4f}")
