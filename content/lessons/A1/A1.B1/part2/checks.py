from qcheck import check, expect


def company(ticker, sector, pe, roe, market_cap_m, debt_to_equity):
    """A full record, as part 1 produces it."""
    return {
        "ticker": ticker,
        "name": f"{ticker} plc",
        "sector": sector,
        "currency": "USD",
        "price": 50.0,
        "market_cap_m": market_cap_m,
        "eps": 2.5 if pe is not None else -1.0,
        "pe": pe,
        "pb": 2.0,
        "roe": roe,
        "dividend_yield": 0.02,
        "debt_to_equity": debt_to_equity,
        "one_year_return": 0.05,
    }


def book():
    return [
        company("MSG", "Utilities", 12.0, 0.09, 5200.0, 1.40),
        company("ALD", "Technology", 18.0, 0.13, 4400.0, 0.40),
        company("HLD", "Technology", None, -0.17, 4420.0, 0.46),
        company("NGB", "Consumer Staples", 12.7, 0.08, 8430.0, 0.50),
        company("KSC", "Financials", 7.0, 0.07, 530.0, 1.63),
        company("VRC", "Technology", 35.4, 0.31, 2300.0, 0.00),
        company("FEL", "Utilities", 15.0, 0.13, 900.0, 1.10),
    ]


def tickers(records, what):
    expect.is_type(records, list, what=what)
    return [record["ticker"] for record in records]


UNDEFINED = (
    "An undefined P/E is not a small P/E. A company without one must fail every `max_pe` test, "
    "and must not be excluded by screens that say nothing about P/E."
)
NONE_VS_FALSY = (
    "`None` means the argument was not given. Any other value was given, including 0 and an "
    "empty collection. Check how you decide whether an argument was supplied."
)
TIES = (
    "The ordering must be fully determined: equal values are ordered by ticker, alphabetically, whether "
    "the ranking is ascending or descending."
)


@check("With no criteria, every company passes, in the original order", concept="py.default_args")
def no_criteria(s):
    records = book()
    result = s.call("screen", records)
    expect.equal(tickers(result, "screen(records)"), [r["ticker"] for r in records], what="tickers of screen(records)")


@check("max_pe keeps companies with a P/E at or below the limit", concept="py.conditionals")
def max_pe_inclusive(s):
    result = s.call("screen", book(), max_pe=12.7)
    expect.equal(tickers(result, "screen(records, max_pe=12.7)"), ["MSG", "NGB", "KSC"], what="tickers of screen(records, max_pe=12.7)")


@check("A company with an undefined P/E never passes a max_pe test", category="edge", concept="py.conditionals", feedback=UNDEFINED)
def undefined_pe_fails(s):
    result = s.call("screen", book(), max_pe=1000)
    found = tickers(result, "screen(records, max_pe=1000)")
    expect.true("HLD" not in found, "`screen(records, max_pe=1000)` let through HLD, whose P/E is undefined.")
    expect.equal(found, ["MSG", "ALD", "NGB", "KSC", "VRC", "FEL"], what="tickers of screen(records, max_pe=1000)")


@check("An undefined P/E does not exclude a company from other screens", category="edge", concept="py.conditionals", feedback=UNDEFINED)
def undefined_pe_other_screens(s):
    result = s.call("screen", book(), sectors=["Technology"], min_market_cap_m=4000)
    expect.equal(
        tickers(result, "screen(records, sectors=['Technology'], min_market_cap_m=4000)"),
        ["ALD", "HLD"],
        what="tickers of screen(records, sectors=['Technology'], min_market_cap_m=4000)",
    )


@check("Criteria combine: a company must pass all of them", concept="py.comprehensions")
def combined(s):
    result = s.call("screen", book(), max_pe=20, min_roe=0.08, max_debt_to_equity=1.2)
    expect.equal(
        tickers(result, "screen(records, max_pe=20, min_roe=0.08, max_debt_to_equity=1.2)"),
        ["ALD", "NGB", "FEL"],
        what="tickers of screen(records, max_pe=20, min_roe=0.08, max_debt_to_equity=1.2)",
    )


@check(
    "screen returns a new list and leaves the universe unchanged",
    category="quality",
    concept="py.lists",
    feedback="Build and return a new list. Removing items from the list you were given changes the "
    "universe for everyone who uses it afterwards.",
)
def screen_no_mutation(s):
    records = book()
    result = s.expect_no_mutation("screen", records, max_pe=15, sectors=["Utilities"])
    expect.true(result is not records, "`screen` returned the very list it was given. Return a new list.")
    everything = s.call("screen", records)
    expect.true(isinstance(everything, list), "`screen(records)` should return a list.")


@check("rank orders by a field, largest first by default", concept="py.sorting_keys")
def rank_descending(s):
    result = s.call("rank", book(), "market_cap_m")
    expect.equal(
        tickers(result, 'rank(records, "market_cap_m")'),
        ["NGB", "MSG", "HLD", "ALD", "VRC", "FEL", "KSC"],
        what='tickers of rank(records, "market_cap_m")',
    )


@check("rank can order smallest first, and top limits the result", concept="py.default_args")
def rank_ascending_top(s):
    result = s.call("rank", book(), "debt_to_equity", descending=False, top=3)
    expect.equal(
        tickers(result, 'rank(records, "debt_to_equity", descending=False, top=3)'),
        ["VRC", "ALD", "HLD"],
        what='tickers of rank(records, "debt_to_equity", descending=False, top=3)',
    )


@check("Ties are broken by ticker, alphabetically", category="edge", concept="py.sorting_keys", feedback=TIES)
def rank_ties(s):
    by_ticker = {r["ticker"]: r for r in book()}
    records = [by_ticker["FEL"], by_ticker["MSG"], by_ticker["ALD"], by_ticker["KSC"]]
    result = s.call("rank", records, "roe")
    expect.equal(tickers(result, 'rank(records, "roe")'), ["ALD", "FEL", "MSG", "KSC"], what='tickers of rank(records, "roe")')
    result = s.call("rank", records, "roe", descending=False)
    expect.equal(
        tickers(result, 'rank(records, "roe", descending=False)'),
        ["KSC", "MSG", "ALD", "FEL"],
        what='tickers of rank(records, "roe", descending=False)',
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.default_args",
    feedback="A hidden case uses arguments whose value is zero or empty, such as `min_roe=0` (no "
    "loss-makers), `top=0`, and a `sectors` collection given as a set or a tuple. " + NONE_VS_FALSY,
)
def zero_is_a_criterion(s):
    result = s.call("screen", book(), min_roe=0)
    expect.equal(tickers(result, "screen"), ["MSG", "ALD", "NGB", "KSC", "VRC", "FEL"], what="tickers")
    result = s.call("screen", book(), max_debt_to_equity=0)
    expect.equal(tickers(result, "screen"), ["VRC"], what="tickers")
    result = s.call("screen", book(), sectors=[])
    expect.equal(tickers(result, "screen"), [], what="tickers")
    result = s.call("screen", book(), sectors={"Utilities", "Financials"}, min_market_cap_m=0)
    expect.equal(tickers(result, "screen"), ["MSG", "KSC", "FEL"], what="tickers")
    result = s.call("screen", book(), sectors=("Technology",), max_pe=18.0)
    expect.equal(tickers(result, "screen"), ["ALD"], what="tickers")
    result = s.call("rank", book(), "roe", top=0)
    expect.equal(tickers(result, "rank"), [], what="tickers")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.sorting_keys",
    feedback="A hidden case ranks by a field in which some companies have no value, in both directions, "
    "with ties, and asks for more records than exist. Undefined values belong at the end whichever way "
    "the ranking runs. " + TIES,
)
def rank_undefined_and_ties(s):
    records = book() + [
        company("ELB", "Healthcare", None, -0.07, 16800.0, 0.39),
        company("DVR", "Industrials", 12.0, 0.15, 510.0, 0.45),
    ]
    result = s.call("rank", records, "pe", descending=False)
    expect.equal(
        tickers(result, "rank"), ["KSC", "DVR", "MSG", "NGB", "FEL", "ALD", "VRC", "ELB", "HLD"], what="tickers"
    )
    result = s.call("rank", records, "pe")
    expect.equal(
        tickers(result, "rank"), ["VRC", "ALD", "FEL", "NGB", "DVR", "MSG", "KSC", "ELB", "HLD"], what="tickers"
    )
    result = s.call("rank", records, "pe", top=50)
    expect.equal(len(result), 9, what="len(rank(records, field, top=50))")
    result = s.call("rank", records, "roe", top=2)
    expect.equal(tickers(result, "rank"), ["VRC", "DVR"], what="tickers")


@check(
    "Hidden check",
    hidden=True,
    category="quality",
    concept="py.lists",
    feedback="A hidden case checks that `rank` leaves the list it was given in its original order and "
    "returns a different list. `sorted()` builds a new list; `list.sort()` reorders the one you were "
    "handed.",
)
def rank_no_mutation(s):
    records = book()
    result = s.expect_no_mutation("rank", records, "roe", descending=False)
    expect.true(result is not records, "`rank` returned the very list it was given.")
    result = s.expect_no_mutation("rank", records, "pe", top=2)
    expect.equal(len(result), 2, what="len(rank(records, 'pe', top=2))")
