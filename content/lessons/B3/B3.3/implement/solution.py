SENSITIVITY = 0.75           # P(flag | misstated)
FALSE_POSITIVE_RATE = 0.08   # P(flag | sound)
BASE_RATE = 0.02             # research's assumption


def prob_flag(prior, sensitivity, false_positive_rate):
    """P(flag), by the law of total probability: from misstated companies plus from sound ones."""
    return sensitivity * prior + false_positive_rate * (1 - prior)


def posterior(prior, sensitivity, false_positive_rate):
    """P(misstated | flag), by Bayes' theorem."""
    return sensitivity * prior / prob_flag(prior, sensitivity, false_positive_rate)


def to_odds(p):
    """Odds of a probability below 1."""
    return p / (1 - p)


def to_probability(odds):
    """The probability for given odds."""
    return odds / (1 + odds)


def update(prior, likelihood_ratios):
    """Probability after updating `prior` with each likelihood ratio, in odds form.

    Assumes the pieces of evidence are conditionally independent given the truth. A prior of 1 is certainty,
    which no evidence can move (and which has no finite odds).
    """
    if prior == 1:
        return 1.0
    odds = to_odds(prior)
    for ratio in likelihood_ratios:
        odds *= ratio
    return to_probability(odds)


print(f"P(flag) = {prob_flag(BASE_RATE, SENSITIVITY, FALSE_POSITIVE_RATE):.4f}")
print(f"P(misstated | flag) = {posterior(BASE_RATE, SENSITIVITY, FALSE_POSITIVE_RATE):.4f}")
for base_rate in (0.005, 0.02, 0.05, 0.10, 0.30):
    print(f"  base rate {base_rate:.3f}: {posterior(base_rate, SENSITIVITY, FALSE_POSITIVE_RATE):.3f}")
