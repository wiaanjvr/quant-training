from qcheck import CheckFailed, check, expect

PACK = [
    {"ticker": "HLX", "weight": 0.12, "return_1y": 0.18, "pe": 14.2},
    {"ticker": "ORB", "weight": 0.31, "return_1y": -0.04, "pe": 9.8},
    {"ticker": "VHG", "weight": 0.07, "return_1y": 0.26, "pe": 31.5},
    {"ticker": "KDR", "weight": 0.27, "return_1y": 0.09, "pe": 22.0},
    {"ticker": "TMS", "weight": 0.23, "return_1y": 0.02, "pe": 18.0},
]
LARGER_PACK = PACK + [
    {"ticker": "PYR", "weight": 0.04, "return_1y": 0.31, "pe": 44.0},
    {"ticker": "SLT", "weight": 0.02, "return_1y": 0.05, "pe": 12.5},
]


def run(s, what, name, *args, **kwargs):
    """Call a player function, describing the call in the words the player would use."""
    try:
        return s.call(name, *args, **kwargs)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise


def unchanged(s, what, name, *args, **kwargs):
    """Like run, but also fails if the function modified what it was given."""
    try:
        return s.expect_no_mutation(name, *args, **kwargs)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise


def names(result, what):
    """The tickers of a list of holdings, with a readable failure if it is not one."""
    expect.is_type(result, list, what=what)
    found = []
    for item in result:
        expect.true(
            isinstance(item, dict) and "ticker" in item,
            f"`{what}` should be a list of holding dicts, but it contains {item!r}.",
        )
        found.append(item["ticker"])
    return found


@check("rank_holdings: largest first by default", concept="py.sorting_keys")
def rank_default(s):
    what = 'rank_holdings(pack, "return_1y")'
    result = run(s, what, "rank_holdings", PACK, "return_1y")
    expect.equal(names(result, what), ["VHG", "HLX", "KDR", "TMS", "ORB"], what=f"the tickers of {what}")
    what = 'rank_holdings(pack, "weight")'
    result = run(s, what, "rank_holdings", PACK, "weight")
    expect.equal(names(result, what), ["ORB", "KDR", "TMS", "HLX", "VHG"], what=f"the tickers of {what}")


@check("rank_holdings: descending=False puts the smallest first", concept="py.default_args")
def rank_ascending(s):
    what = 'rank_holdings(pack, "pe", descending=False)'
    result = run(s, what, "rank_holdings", PACK, "pe", descending=False)
    expect.equal(names(result, what), ["ORB", "HLX", "TMS", "KDR", "VHG"], what=f"the tickers of {what}")


@check(
    "rank_holdings: holdings with equal values keep their original order",
    category="edge",
    concept="py.sorting_keys",
    feedback="`sorted(..., reverse=True)` keeps tied items in the order they arrived. Sorting ascending "
    "and then reversing the list flips them, which is how two scripts came to disagree about fifth place.",
)
def rank_ties(s):
    tied = [
        {"ticker": "HLX", "weight": 0.20},
        {"ticker": "ORB", "weight": 0.30},
        {"ticker": "VHG", "weight": 0.20},
        {"ticker": "KDR", "weight": 0.30},
    ]
    what = 'rank_holdings(tied, "weight")'
    result = run(s, what, "rank_holdings", tied, "weight")
    expect.equal(names(result, what), ["ORB", "KDR", "HLX", "VHG"], what=f"the tickers of {what}")


@check(
    "rank_holdings leaves the list it was given unchanged",
    category="quality",
    concept="py.functions",
    feedback="`holdings.sort()` reorders the caller's own list. `sorted(holdings, ...)` builds a new "
    "list and leaves the original alone.",
)
def rank_no_mutation(s):
    unchanged(s, 'rank_holdings(pack, "weight")', "rank_holdings", [dict(h) for h in PACK], "weight")


@check("top_n: five holdings by default", concept="py.default_args")
def top_default(s):
    what = 'top_n(larger_pack, "return_1y")'
    result = run(s, what, "top_n", LARGER_PACK, "return_1y")
    expect.equal(names(result, what), ["PYR", "VHG", "HLX", "KDR", "SLT"], what=f"the tickers of {what}")


@check("top_n: n can be set by name, and may exceed the number of holdings", category="edge", concept="py.default_args")
def top_keyword(s):
    what = 'top_n(pack, "weight", n=2)'
    result = run(s, what, "top_n", PACK, "weight", n=2)
    expect.equal(names(result, what), ["ORB", "KDR"], what=f"the tickers of {what}")
    what = 'top_n(pack, "weight", n=10)'
    result = run(s, what, "top_n", PACK, "weight", n=10)
    expect.equal(names(result, what), ["ORB", "KDR", "TMS", "HLX", "VHG"], what=f"the tickers of {what}")


@check("tickers: the tickers in the order given", concept="py.comprehensions")
def tickers_basic(s):
    result = run(s, "tickers(pack)", "tickers", PACK)
    expect.equal(result, ["HLX", "ORB", "VHG", "KDR", "TMS"], what="tickers(pack)")
    expect.equal(run(s, "tickers([])", "tickers", []), [], what="tickers([])")


@check(
    "top_n is built on rank_holdings, and tickers on a comprehension",
    category="quality",
    concept="py.functions",
    feedback="The point of small functions is that each idea is written once. If `top_n` sorts for "
    "itself, the firm has two definitions of a ranking again.",
)
def composed(s):
    expect.true(
        s.uses_call("rank_holdings", within="top_n"),
        "`top_n` should call `rank_holdings` instead of sorting the holdings itself.",
    )
    expect.true(
        s.uses_comprehension(within="tickers"),
        "`tickers` should build its list with a comprehension.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.sorting_keys",
    feedback="A hidden case ranks by a value that is negative for some holdings, asks for the top "
    "nothing, and passes a pack with one holding or none. Slicing and sorting both cope with short and "
    "empty lists without any special handling.",
)
def short_and_negative(s):
    losses = [
        {"ticker": "HLX", "return_1y": -0.12},
        {"ticker": "ORB", "return_1y": -0.31},
        {"ticker": "VHG", "return_1y": 0.0},
    ]
    result = run(s, "rank_holdings(...)", "rank_holdings", losses, "return_1y")
    expect.equal(names(result, "rank_holdings(...)"), ["VHG", "HLX", "ORB"], what="the ranking")
    expect.equal(run(s, "top_n(...)", "top_n", losses, "return_1y", n=0), [], what="top_n with n=0")
    expect.equal(run(s, "rank_holdings([], ...)", "rank_holdings", [], "weight"), [], what="ranking an empty pack")
    single = [{"ticker": "KDR", "weight": 1.0}]
    result = run(s, "top_n(...)", "top_n", single, "weight")
    expect.equal(names(result, "top_n(...)"), ["KDR"], what="the top of a single holding")
