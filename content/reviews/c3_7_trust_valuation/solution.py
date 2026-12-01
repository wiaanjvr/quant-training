from statistics import median


def stake_value(peer_multiples, ebitda, net_debt, stake):
    """Value of `stake` of the shares, from the median meaningful peer EV/EBITDA.

    Only positive multiples describe their company; at least three are needed for a median worth quoting.
    The multiple gives an enterprise value, so net debt comes off before the stake, and never below zero.
    """
    usable = [m for m in peer_multiples.values() if m is not None and m > 0]
    if len(usable) < 3:
        raise ValueError(f"only {len(usable)} meaningful peer multiples; a median needs at least three")
    equity = median(usable) * ebitda - net_debt
    return max(equity, 0.0) * stake


peers = {"SMLE": 9.8, "DENT": 11.4, "ORTH": -6.2, "BRCE": 8.7, "GUMS": None, "CRWN": 12.9}
print(f"The trust's 40%: {stake_value(peers, 14.6, 22.0, 0.40):.2f}m")
