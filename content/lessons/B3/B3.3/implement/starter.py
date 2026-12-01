SENSITIVITY = 0.75           # P(flag | misstated)
FALSE_POSITIVE_RATE = 0.08   # P(flag | sound)
BASE_RATE = 0.02             # research's assumption


def prob_flag(prior, sensitivity, false_positive_rate):
    """P(flag), when `prior` is the probability that the accounts are misstated."""
    ...


def posterior(prior, sensitivity, false_positive_rate):
    """P(misstated | flag)."""
    ...


def to_odds(p):
    """Odds of a probability below 1."""
    ...


def to_probability(odds):
    """The probability for given odds."""
    ...


def update(prior, likelihood_ratios):
    """Probability after updating `prior` with each likelihood ratio, in odds form."""
    ...
