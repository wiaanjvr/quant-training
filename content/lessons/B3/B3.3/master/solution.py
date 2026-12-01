TESTS = {
    "receivables": (0.60, 0.10),
    "capitalisation": (0.45, 0.12),
    "one_off_gain": (0.35, 0.06),
    "auditor_change": (0.15, 0.02),
}
BRIGHTWATER = {"receivables": True, "capitalisation": True, "one_off_gain": True, "auditor_change": False}
BASE_RATE = 0.02


def likelihood_ratio(fired, sensitivity, false_positive_rate):
    """How much more likely this result is if the accounts are misstated than if they are sound."""
    if fired:
        return sensitivity / false_positive_rate
    return (1 - sensitivity) / (1 - false_positive_rate)


def posterior_after(prior, results, tests):
    """P(misstated | results), updating in odds form with conditionally independent tests."""
    unknown = set(results) - set(tests)
    if unknown:
        raise ValueError(f"no rates for test(s) {sorted(unknown)}")
    if prior in (0, 1):
        return float(prior)            # certainty is not moved by evidence
    odds = prior / (1 - prior)
    for name, fired in results.items():
        odds *= likelihood_ratio(fired, *tests[name])
    return odds / (1 + odds)


def tests_to_reach(prior, sensitivity, false_positive_rate, target):
    """Smallest number of such tests, all firing, that takes `prior` to at least `target`."""
    if prior >= target:
        return 0
    ratio = sensitivity / false_positive_rate
    if ratio <= 1 or target >= 1:
        raise ValueError("no number of these tests can reach that target")
    odds, count = prior / (1 - prior), 0
    while odds / (1 + odds) < target:
        odds *= ratio
        count += 1
    return count


trail, so_far = [BASE_RATE], {}
for name, fired in BRIGHTWATER.items():
    so_far[name] = fired
    trail.append(posterior_after(BASE_RATE, so_far, TESTS))
print("Trail:", " -> ".join(f"{p:.3f}" for p in trail))
print(f"Tests like 'receivables' needed to reach 0.5: {tests_to_reach(BASE_RATE, 0.60, 0.10, 0.5)}")
