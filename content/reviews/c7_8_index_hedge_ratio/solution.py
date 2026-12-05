def hedge_units(contracts, multiplier, delta):
    """Index units to hold so that the calls' delta is cancelled (negative means sell)."""
    return -contracts * multiplier * delta


def delta_after_move(delta, gamma, move):
    """One option's delta after the index moves by `move` points, to first order in gamma."""
    return delta + gamma * move


print(hedge_units(250, 10, 0.62), round(delta_after_move(0.62, 0.0011, 0.02 * 1139.57), 4))
