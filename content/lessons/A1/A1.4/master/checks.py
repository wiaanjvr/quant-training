from qcheck import CheckFailed, check, expect

WATCHLIST = [
    {"ticker": "HLX", "market_cap": 14_200, "price": 84.0, "eps": 6.0},
    {"ticker": "ORB", "market_cap": 1_150, "price": 12.4, "eps": 1.1},
    {"ticker": "VHG", "market_cap": 6_800, "price": 63.0, "eps": 2.0},
    {"ticker": "KDR", "market_cap": 9_300, "price": 21.5, "eps": -0.8},
    {"ticker": "TMS", "market_cap": 3_050, "price": 45.0, "eps": 3.0},
]
HLX_PRICES = [100, 104, 112, 108, 96, 91, 99, 107, 118, 111, 103, 109]


def run_screen(s, what, companies, min_market_cap, max_pe):
    """Call the player's screen and check the shape of what comes back."""
    try:
        result = s.call("screen", companies, min_market_cap, max_pe)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise
    expect.is_type(result, dict, what=what)
    expect.true(
        "passed" in result and "rejected" in result,
        f'`{what}` should return a dict with the keys "passed" and "rejected", but its keys are {sorted(result)}.',
    )
    expect.is_type(result["passed"], list, what=f'{what}["passed"]')
    expect.is_type(result["rejected"], dict, what=f'{what}["rejected"]')
    return result


@check("screen: the tickers that pass, in the order given", concept="py.loops")
def screen_passed(s):
    what = "screen(watchlist, 2_000, 18.0)"
    result = run_screen(s, what, WATCHLIST, 2_000, 18.0)
    expect.equal(result["passed"], ["HLX", "TMS"], what=f'{what}["passed"]')


@check("screen: every other ticker is rejected with its reason", concept="py.conditionals")
def screen_reasons(s):
    what = "screen(watchlist, 2_000, 18.0)"
    result = run_screen(s, what, WATCHLIST, 2_000, 18.0)
    expect.equal(
        result["rejected"],
        {"ORB": "too small", "VHG": "too expensive", "KDR": "no meaningful P/E"},
        what=f'{what}["rejected"]',
    )


@check(
    "screen: when several reasons apply, the first in the stated order is reported",
    concept="py.conditionals",
    feedback="The specification fixes which reason wins: too small, then no meaningful P/E, then too "
    "expensive. The order in which your conditions are tested is that rule.",
)
def screen_precedence(s):
    companies = [
        {"ticker": "PYR", "market_cap": 400, "price": 9.0, "eps": -1.2},
        {"ticker": "SLT", "market_cap": 650, "price": 90.0, "eps": 1.5},
        {"ticker": "KDR", "market_cap": 9_300, "price": 21.5, "eps": -0.8},
    ]
    what = "screen(companies, 2_000, 18.0)"
    result = run_screen(s, what, companies, 2_000, 18.0)
    expect.equal(
        result["rejected"],
        {"PYR": "too small", "SLT": "too small", "KDR": "no meaningful P/E"},
        what=f'{what}["rejected"]',
    )


@check(
    "screen: limits include the boundary, and an empty watchlist gives empty results",
    category="edge",
    concept="py.conditionals",
    feedback="'At least' and 'at most' include the limit itself. With no companies there is nothing to "
    "pass and nothing to reject, but the result still has both keys.",
)
def screen_edges(s):
    on_the_line = [{"ticker": "TMS", "market_cap": 2_000, "price": 54.0, "eps": 3.0}]
    what = "screen(companies, 2_000, 18.0)"
    result = run_screen(s, what, on_the_line, 2_000, 18.0)
    expect.equal(result["passed"], ["TMS"], what=f'{what}["passed"]')
    empty = run_screen(s, "screen([], 2_000, 18.0)", [], 2_000, 18.0)
    expect.equal(empty, {"passed": [], "rejected": {}}, what="screen([], 2_000, 18.0)")


@check("longest_underwater: five consecutive months below the high of 112", concept="py.accumulators")
def underwater_example(s):
    s.expect_call("longest_underwater", HLX_PRICES, returns=5)


@check("longest_underwater: a series that never falls below a high gives 0", category="edge", concept="py.accumulators")
def underwater_none(s):
    s.expect_call("longest_underwater", [50.0, 55.0, 55.0, 61.0], returns=0)
    s.expect_call("longest_underwater", [42.0], returns=0)
    s.expect_call("longest_underwater", [], returns=0)


@check("years_to_recover: whole years of compounding back to the peak", concept="py.loops")
def recover_basic(s):
    s.expect_call("years_to_recover", -0.25, 0.10, returns=4)
    s.expect_call("years_to_recover", -0.10, 0.20, returns=1)
    s.expect_call("years_to_recover", 0.0, 0.07, returns=0)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.conditionals",
    feedback="A hidden case contains companies whose earnings are absent: the key is missing from the "
    "record, or its value is None, or it is zero. None of them has a meaningful P/E, however generous "
    "the limit, and none of them should cause an error.",
)
def screen_missing_earnings(s):
    companies = [
        {"ticker": "HLX", "market_cap": 14_200, "price": 84.0, "eps": 6.0},
        {"ticker": "PYR", "market_cap": 5_400, "price": 31.0},
        {"ticker": "SLT", "market_cap": 7_700, "price": 18.0, "eps": None},
        {"ticker": "ELM", "market_cap": 2_900, "price": 44.0, "eps": 0.0},
        {"ticker": "KDR", "market_cap": 9_300, "price": 21.5, "eps": -0.8},
    ]
    result = run_screen(s, "screen(companies, 2_000, 1_000_000)", companies, 2_000, 1_000_000)
    expect.equal(result["passed"], ["HLX"], what='screen(...)["passed"]')
    expect.equal(
        result["rejected"],
        {
            "PYR": "no meaningful P/E",
            "SLT": "no meaningful P/E",
            "ELM": "no meaningful P/E",
            "KDR": "no meaningful P/E",
        },
        what='screen(...)["rejected"]',
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.accumulators",
    feedback="A hidden case has a run that is still going when the prices end, a price that climbs back "
    "exactly to the previous high, and a later run that is longer than an earlier one. Keep the current "
    "run and the longest run in separate variables, and compare them every time the current run grows.",
)
def underwater_hidden(s):
    s.expect_call("longest_underwater", [100, 110, 105, 104, 103], returns=3)
    s.expect_call("longest_underwater", [100, 90, 100, 95, 97, 99, 101], returns=3)
    s.expect_call("longest_underwater", [50, 40, 60, 55, 52, 58, 59, 61, 60], returns=4)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.loops",
    feedback="A hidden case asks about a holding that is flat or shrinking after its fall. Before a "
    "`while` loop starts, ask what would make its condition stay true for ever, and deal with that first.",
)
def recover_hidden(s):
    s.expect_call("years_to_recover", -0.50, 0.08, returns=10)
    s.expect_call("years_to_recover", -0.01, 0.005, returns=3)
    s.expect_call("years_to_recover", -0.20, 0.0, returns=None)
    s.expect_call("years_to_recover", -0.20, -0.03, returns=None)
