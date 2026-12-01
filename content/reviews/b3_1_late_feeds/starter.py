import numpy as np

FEEDS = [0.02, 0.01, 0.03, 0.015]   # custodian, FX, prices, corporate actions


def p_any_late(probs):
    """Chance that at least one feed is late on a night, with unconnected feeds."""
    ...


def p_clean_run(probs, nights):
    """Chance that every feed is on time on every one of `nights` nights."""
    ...


print(p_any_late(FEEDS), p_clean_run(FEEDS, 5))
