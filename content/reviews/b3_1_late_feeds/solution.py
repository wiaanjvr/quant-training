import numpy as np

FEEDS = [0.02, 0.01, 0.03, 0.015]   # custodian, FX, prices, corporate actions


def p_any_late(probs):
    """Chance that at least one feed is late on a night, with unconnected feeds: the complement of none."""
    return float(1 - np.prod(1 - np.asarray(probs, dtype=float)))


def p_clean_run(probs, nights):
    """Chance that every feed is on time on every one of `nights` nights, with unconnected nights."""
    return float(np.prod(1 - np.asarray(probs, dtype=float)) ** nights)


print(f"At least one late tonight: {p_any_late(FEEDS):.4f}; a clean five-night week: {p_clean_run(FEEDS, 5):.4f}")
