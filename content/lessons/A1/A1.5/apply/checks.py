from qcheck import CheckFailed, check, expect

BOOK = [
    {"ticker": "HLX", "sector": "Healthcare", "weight": 0.12, "return_1y": 0.18, "pe": 14.2},
    {"ticker": "ORB", "sector": "Consumer", "weight": 0.31, "return_1y": -0.04, "pe": 9.8},
    {"ticker": "VHG", "sector": "Technology", "weight": 0.07, "return_1y": 0.26, "pe": 31.5},
    {"ticker": "KDR", "sector": "Industrials", "weight": 0.27, "return_1y": 0.09, "pe": None},
    {"ticker": "TMS", "sector": "Technology", "weight": 0.23, "return_1y": -0.02, "pe": 18.0},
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
    expect.is_type(result, list, what=what)
    found = []
    for item in result:
        expect.true(
            isinstance(item, dict) and "ticker" in item,
            f"`{what}` should be a list of holding dicts, but it contains {item!r}.",
        )
        found.append(item["ticker"])
    return found


def has_no_pe(holding):
    return holding["pe"] is None


@check("filter_holdings: the question is supplied as a lambda", concept="py.lambda")
def filter_lambda(s):
    what = 'filter_holdings(book, lambda holding: holding["return_1y"] < 0)'
    result = run(s, what, "filter_holdings", BOOK, lambda holding: holding["return_1y"] < 0)
    expect.equal(names(result, what), ["ORB", "TMS"], what=f"the tickers of {what}")


@check("filter_holdings: a named function works as the predicate too", concept="py.functions")
def filter_named(s):
    what = "filter_holdings(book, has_no_pe)"
    result = run(s, what, "filter_holdings", BOOK, has_no_pe)
    expect.equal(names(result, what), ["KDR"], what=f"the tickers of {what}")


@check("filter_holdings: when nothing matches, the result is an empty list", category="edge", concept="py.comprehensions")
def filter_nothing(s):
    what = 'filter_holdings(book, lambda holding: holding["weight"] > 0.9)'
    result = run(s, what, "filter_holdings", BOOK, lambda holding: holding["weight"] > 0.9)
    expect.equal(result, [], what=what)


@check("concentration: the three largest weights by default", concept="py.default_args")
def concentration_default(s):
    result = run(s, "concentration(book)", "concentration", BOOK)
    expect.close(result, 0.81, tol=1e-9, what="concentration(book)")


@check("concentration: n can be set by name, and may exceed the number of holdings", category="edge", concept="py.default_args")
def concentration_n(s):
    expect.close(run(s, "concentration(book, n=1)", "concentration", BOOK, n=1), 0.31, tol=1e-9, what="concentration(book, n=1)")
    expect.close(run(s, "concentration(book, n=10)", "concentration", BOOK, n=10), 1.0, tol=1e-9, what="concentration(book, n=10)")


@check(
    "concentration does not reorder or change the holdings it is given",
    category="quality",
    concept="py.scope",
    feedback="Ranking with `holdings.sort()` reorders the caller's list as a side effect. Sort into a "
    "new list with `sorted()` and leave the argument alone.",
)
def concentration_no_mutation(s):
    unchanged(s, "concentration(book)", "concentration", [dict(holding) for holding in BOOK])


@check("weight_by_sector: total weight held in each sector", concept="py.functions")
def sector_basic(s):
    result = run(s, "weight_by_sector(book)", "weight_by_sector", BOOK)
    expect.is_type(result, dict, what="weight_by_sector(book)")
    expect.equal(
        sorted(result),
        ["Consumer", "Healthcare", "Industrials", "Technology"],
        what="sorted(weight_by_sector(book))",
    )
    for sector, expected in [("Healthcare", 0.12), ("Consumer", 0.31), ("Technology", 0.30), ("Industrials", 0.27)]:
        expect.close(result[sector], expected, tol=1e-9, what=f'weight_by_sector(book)["{sector}"]')


@check("weight_by_sector: the sector totals add up to the whole portfolio", category="numerical", concept="fin.portfolio_weights")
def sector_total(s):
    portfolio = [
        {"ticker": "HLX", "sector": "Healthcare", "weight": 0.1375},
        {"ticker": "ORB", "sector": "Consumer", "weight": 0.2210},
        {"ticker": "VHG", "sector": "Technology", "weight": 0.0905},
        {"ticker": "TMS", "sector": "Technology", "weight": 0.1930},
        {"ticker": "PYR", "sector": "Technology", "weight": 0.1080},
        {"ticker": "SLT", "sector": "Utilities", "weight": 0.2500},
    ]
    result = run(s, "weight_by_sector(portfolio)", "weight_by_sector", portfolio)
    expect.is_type(result, dict, what="weight_by_sector(portfolio)")
    expect.close(sum(result.values()), 1.0, tol=1e-9, what="sum(weight_by_sector(portfolio).values())")
    expect.close(result.get("Technology"), 0.3915, tol=1e-9, what='weight_by_sector(portfolio)["Technology"]')


@check(
    "Calling a function twice with the same holdings gives the same answer",
    concept="py.scope",
    feedback="If a second call gives a different answer, something survived from the first: a mutable "
    "default argument, or a variable that lives outside the function. Create the dict or list inside "
    "the function, every time it runs.",
)
def no_state_between_calls(s):
    first = run(s, "weight_by_sector(book)", "weight_by_sector", BOOK)
    second = run(s, "weight_by_sector(book)", "weight_by_sector", BOOK)
    expect.is_type(second, dict, what="weight_by_sector(book)")
    expect.true(
        first is not second,
        "Two calls to `weight_by_sector` returned the very same dict object. Each call should build its own.",
    )
    for sector, expected in [("Healthcare", 0.12), ("Technology", 0.30)]:
        expect.close(second.get(sector), expected, tol=1e-9, what=f'the second weight_by_sector(book)["{sector}"]')
    again = run(s, "filter_holdings(book, has_no_pe)", "filter_holdings", BOOK, has_no_pe)
    again = run(s, "filter_holdings(book, has_no_pe)", "filter_holdings", BOOK, has_no_pe)
    expect.equal(names(again, "filter_holdings(book, has_no_pe)"), ["KDR"], what="the second filter_holdings(book, has_no_pe)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.comprehensions",
    feedback="A hidden case passes an empty portfolio, a portfolio in a single sector, and asks for the "
    "largest nothing. An empty list has no holdings to select, a concentration of zero and no sectors; "
    "none of your functions should need a special case to say so.",
)
def empty_and_single(s):
    expect.equal(run(s, "filter_holdings([], ...)", "filter_holdings", [], has_no_pe), [], what="filtering an empty portfolio")
    expect.close(run(s, "concentration([])", "concentration", []), 0.0, what="the concentration of an empty portfolio")
    expect.close(run(s, "concentration(..., n=0)", "concentration", BOOK, n=0), 0.0, what="the concentration of the largest zero positions")
    expect.equal(run(s, "weight_by_sector([])", "weight_by_sector", []), {}, what="the sectors of an empty portfolio")
    one_sector = [
        {"ticker": "VHG", "sector": "Technology", "weight": 0.4},
        {"ticker": "TMS", "sector": "Technology", "weight": 0.6},
    ]
    result = run(s, "weight_by_sector(...)", "weight_by_sector", one_sector)
    expect.is_type(result, dict, what="weight_by_sector(...)")
    expect.equal(sorted(result), ["Technology"], what="the sectors found")
    expect.close(result["Technology"], 1.0, tol=1e-9, what="the single sector's weight")
