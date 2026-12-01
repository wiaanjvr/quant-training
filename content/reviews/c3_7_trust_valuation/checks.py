from qcheck import check, expect

PEERS = {"SMLE": 9.8, "DENT": 11.4, "ORTH": -6.2, "BRCE": 8.7, "GUMS": None, "CRWN": 12.9}


@check("Meadowbank: the median of the four meaningful multiples, less net debt, times 40%", concept="val.relative_valuation",
       feedback="Leave out the blank and the negative multiple, take the median of 8.7, 9.8, 11.4 and 12.9 "
       "(10.6), apply it to EBITDA to get an enterprise value, take off the net debt, then apply the stake.")
def meadowbank(s):
    expected = ((9.8 + 11.4) / 2 * 14.6 - 22.0) * 0.40
    expect.close(s.call("stake_value", dict(PEERS), 14.6, 22.0, 0.40), expected, rel=1e-9,
                 what="stake_value(peers, 14.6, 22.0, 0.40)")


@check("A loss-maker's negative multiple is left out, not counted as cheap", concept="val.peer_selection",
       feedback="A negative multiple drags the median down, as though making a loss made a company cheap. It "
       "means the multiple has nothing to say about that company: leave it out, as you leave out a blank.")
def no_negative(s):
    peers = {"A": 10.0, "B": 12.0, "C": -40.0, "D": 14.0}
    expect.close(s.call("stake_value", peers, 10.0, 0.0, 1.0), 120.0, rel=1e-9, what="stake_value({A: 10, B: 12, C: -40, D: 14}, 10.0, 0.0, 1.0)")


@check("The median, not the mean", concept="val.relative_valuation")
def uses_median(s):
    peers = {"A": 6.0, "B": 8.0, "C": 30.0}
    expect.close(s.call("stake_value", peers, 10.0, 20.0, 0.5), (8.0 * 10.0 - 20.0) * 0.5, rel=1e-9,
                 what="stake_value({A: 6, B: 8, C: 30}, 10.0, 20.0, 0.5)")


@check("Fewer than three meaningful peers raise ValueError", category="edge", concept="val.peer_selection",
       feedback="Count the meaningful multiples after filtering, and raise `ValueError` when there are fewer "
       "than three.")
def too_few(s):
    expect.raises(ValueError, s.fn("stake_value"), {"A": 9.0, "B": None, "C": -2.0, "D": 11.0}, 10.0, 5.0, 0.4,
                  what="stake_value({A: 9, B: None, C: -2, D: 11}, 10.0, 5.0, 0.4)")


@check("Debt larger than the business leaves the stake worth 0.0", category="edge", concept="val.relative_valuation")
def underwater(s):
    s.expect_call("stake_value", {"A": 5.0, "B": 6.0, "C": 7.0}, 10.0, 80.0, 0.4, returns=0.0, tol=1e-12)
