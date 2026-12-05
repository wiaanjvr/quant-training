def hedge_units(contracts, multiplier, delta):
    """Index units to hold so that the calls' delta is cancelled (negative means sell)."""
    ...


def delta_after_move(delta, gamma, move):
    """One option's delta after the index moves by `move` points, to first order in gamma."""
    ...
