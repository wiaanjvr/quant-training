def stake_value(peer_multiples, ebitda, net_debt, stake):
    """Value of `stake` of the shares, from the median meaningful peer EV/EBITDA."""
    ...


peers = {"SMLE": 9.8, "DENT": 11.4, "ORTH": -6.2, "BRCE": 8.7, "GUMS": None, "CRWN": 12.9}
print(stake_value(peers, 14.6, 22.0, 0.40))
