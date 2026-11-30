from qcheck import check, expect

HELD = ["NGB", "ALD", "MSG", "ALD", "KSC", "NGB", "DVR"]
RESTRICTED = ["VRC", "KSC", "ALD", "HXR"]
COVERAGE = ["ALD", "NGB", "VRC", "FEL", "MSG"]


@check("restricted_holdings finds the tickers on both lists", concept="py.sets")
def overlap(s):
    s.expect_call("restricted_holdings", HELD, RESTRICTED, returns=["ALD", "KSC"])


@check(
    "A ticker held in several accounts appears once",
    concept="py.sets",
    feedback="The answer is a question of membership, so repeats in the input must not produce repeats "
    "in the output. A set holds each value once.",
)
def repeats_collapse(s):
    s.expect_call("restricted_holdings", ["ALD", "ALD", "ALD", "NGB"], ["ALD"], returns=["ALD"])
    s.expect_call("uncovered_holdings", ["DVR", "ALD", "DVR", "KSC", "KSC"], ["ALD"], returns=["DVR", "KSC"])


@check("uncovered_holdings finds what is held but not covered", concept="py.sets")
def uncovered(s):
    s.expect_call("uncovered_holdings", HELD, COVERAGE, returns=["DVR", "KSC"])


@check("No overlap gives an empty list", category="edge", concept="py.sets")
def nothing_in_common(s):
    s.expect_call("restricted_holdings", ["NGB", "MSG"], ["HXR", "TRS"], returns=[])
    s.expect_call("uncovered_holdings", ["NGB", "MSG"], ["MSG", "NGB", "ALD"], returns=[])


@check(
    "The result is a sorted list and the inputs are untouched",
    category="quality",
    concept="py.sets",
    feedback="Return a list in alphabetical order (a set has no order to rely on), and build it without "
    "changing the lists you were given.",
)
def sorted_and_pure(s):
    held, restricted = list(HELD), list(RESTRICTED)
    result = s.expect_no_mutation("restricted_holdings", held, restricted)
    expect.is_type(result, list, what="restricted_holdings(holdings, restricted)")
    result = s.call("uncovered_holdings", ["ZZT", "MSG", "ABE", "KSC"], ["MSG"])
    expect.equal(result, ["ABE", "KSC", "ZZT"], what="uncovered_holdings(['ZZT', 'MSG', 'ABE', 'KSC'], ['MSG'])")
