from qcheck import check, expect


def portfolio():
    return {"ALD": 250_000.0, "NGB": 500_000.0, "MSG": 250_000.0}


DENOMINATOR = (
    "New money raises the value of the whole portfolio as well as the position. Both the top and the "
    "bottom of the fraction change."
)


@check("position_weight is the position's share of the total", concept="fin.portfolio_weights")
def weight(s):
    s.expect_call("position_weight", portfolio(), "ALD", returns=0.25)
    s.expect_call("position_weight", portfolio(), "NGB", returns=0.5)


@check(
    "A ticker that is not held has a weight of 0.0",
    category="edge",
    concept="py.dicts",
    feedback="Looking up a missing key with square brackets raises a KeyError. Not holding a share is "
    "an ordinary case, and a dict method can supply a default for it.",
)
def not_held(s):
    s.expect_call("position_weight", portfolio(), "DVR", returns=0.0)


@check("Buying more of a held position", concept="fin.portfolio_weights", feedback=DENOMINATOR)
def add_to_position(s):
    s.expect_call("weight_after_purchase", portfolio(), "ALD", 250_000.0, returns=0.4)


@check("Buying a new position", category="edge", concept="fin.portfolio_weights", feedback=DENOMINATOR)
def new_position(s):
    s.expect_call("weight_after_purchase", portfolio(), "DVR", 100_000.0, returns=100_000.0 / 1_100_000.0)


@check("A purchase of nothing leaves the weight where it was", category="edge", concept="fin.portfolio_weights")
def no_purchase(s):
    s.expect_call("weight_after_purchase", portfolio(), "MSG", 0.0, returns=0.25)


@check(
    "The portfolio passed in is not changed",
    category="quality",
    concept="py.dicts",
    feedback="This is a what-if calculation. The purchase has not happened, so the dict of values must "
    "be left exactly as it was.",
)
def what_if_only(s):
    result = s.expect_no_mutation("weight_after_purchase", portfolio(), "ALD", 50_000.0)
    expect.is_type(result, (int, float), what='weight_after_purchase(values, "ALD", 50000.0)')
    result = s.expect_no_mutation("position_weight", portfolio(), "DVR")
    expect.is_type(result, (int, float), what='position_weight(values, "DVR")')
