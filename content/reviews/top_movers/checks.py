from qcheck import check, expect


def day():
    return {"ALD": 0.012, "HXR": -0.081, "NGB": 0.034, "KSC": -0.002, "VRC": 0.05}


@check(
    "A fall counts as much as a rise",
    concept="py.sorting_keys",
    feedback="Rank by the size of the move, whatever its sign. The sort key should be computed from the "
    "absolute return.",
)
def by_size(s):
    s.expect_call("top_movers", day(), 2, returns=["HXR", "VRC"])


@check("The whole ranking is in order of size, biggest first", concept="py.sorting_keys")
def full_order(s):
    s.expect_call("top_movers", day(), 5, returns=["HXR", "VRC", "NGB", "ALD", "KSC"])


@check(
    "Equal-sized moves are ordered alphabetically",
    category="edge",
    concept="py.sorting_keys",
    feedback="When two moves are the same size the ticker decides, in alphabetical order. A key that is a "
    "tuple can carry both the size and the tie-breaker.",
)
def ties(s):
    moves = {"MSG": 0.02, "VRC": 0.05, "FEL": 0.02, "ALD": -0.02, "KSC": 0.001}
    s.expect_call("top_movers", moves, 4, returns=["VRC", "ALD", "FEL", "MSG"])


@check("Asking for more movers than there are returns them all; asking for none returns none", category="edge", concept="py.sorting_keys")
def count_edges(s):
    s.expect_call("top_movers", {"NGB": 0.01, "ALD": -0.03}, 10, returns=["ALD", "NGB"])
    s.expect_call("top_movers", day(), 0, returns=[])


@check(
    "The result is a list of tickers and the returns are untouched",
    category="quality",
    concept="py.sorting_keys",
    feedback="Return a list of the ticker strings only, built without changing the dict of returns.",
)
def list_of_tickers(s):
    result = s.expect_no_mutation("top_movers", day(), 3)
    expect.is_type(result, list, what="top_movers(returns, 3)")
    expect.true(all(isinstance(item, str) for item in result), "Every item of the result should be a ticker (a str).")
