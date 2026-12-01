import copy

from qcheck import CheckFailed, check, expect, short

TABLE = [
    {"field": "roe", "test": "at_least", "limit": 0.12},
    {"field": "pe", "test": "at_most", "limit": 15},
    {"field": "debt_to_equity", "test": "at_most", "limit": 1.0},
]

FNM = {"ticker": "FNM", "pe": 14.2, "roe": 0.1437, "debt_to_equity": 0.57, "dividend_yield": 0.0094}
GRB = {"ticker": "GRB", "pe": 10.4, "roe": 0.0997, "debt_to_equity": 2.47, "dividend_yield": 0.0364}
CSM = {"ticker": "CSM", "pe": 36.9, "roe": 0.2799, "debt_to_equity": 0.15, "dividend_yield": 0.0016}
HLD = {"ticker": "HLD", "pe": None, "roe": -0.1735, "debt_to_equity": 0.46, "dividend_yield": 0.0}
CPM = {"ticker": "CPM", "pe": 12.3, "roe": 0.1280, "debt_to_equity": 1.02, "dividend_yield": 0.0372}
SLP = {"ticker": "SLP", "pe": 13.3, "roe": 0.1479, "debt_to_equity": 0.31, "dividend_yield": 0.0296}
RVD = {"ticker": "RVD", "pe": 16.3, "roe": 0.1832, "debt_to_equity": 0.47, "dividend_yield": 0.0450}
STC = {"ticker": "STC", "pe": 10.0, "roe": 0.1357, "debt_to_equity": 0.64, "dividend_yield": 0.0378}
AMM = {"ticker": "AMM", "pe": 8.6, "roe": 0.1229, "debt_to_equity": 0.34, "dividend_yield": 0.0528}
MDO = {"ticker": "MDO", "pe": 7.8, "roe": 0.1245, "debt_to_equity": 0.61, "dividend_yield": 0.0488}
UNIVERSE = [FNM, GRB, CSM, HLD, CPM, SLP, RVD, STC, AMM, MDO]


def by_roe(company):
    return company["roe"]


def use(what, function, *args):
    """Call a function the player's code returned, with a readable failure."""
    try:
        return function(*copy.deepcopy(args))
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001 - the player's function may raise anything
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def screen_from(s, table, what="build_screen(table)", keep=False):
    """Build a screen with the player's build_screen. keep=True passes the table itself, not a copy."""
    builder = s.fn("build_screen")
    try:
        screen = builder(table if keep else copy.deepcopy(table))
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.true(
        callable(screen),
        f"`{what}` should return a function that takes a company, but it returned "
        f"{short(screen)} ({type(screen).__name__}).",
    )
    return screen


def failures(screen, company, what):
    result = use(what, screen, company)
    expect.is_type(result, list, what=what)
    return result


def tallied(s, screen, what="with_tally(screen)"):
    pair = use(what, s.fn("with_tally"), screen)
    expect.true(
        isinstance(pair, (tuple, list)) and len(pair) == 2 and callable(pair[0]) and callable(pair[1]),
        f"`{what}` should return two functions, `(counting_screen, tally)`, but it returned {short(pair)}.",
    )
    return pair[0], pair[1]


@check(
    "build_screen: the failed fields, in table order",
    concept="py.closures",
    feedback="The screen should apply every row of the table, each with its own field and limit. If "
    "every criterion seems to be using the last row's settings, the functions built in your loop are "
    "sharing one loop variable: build each test in a small factory so that it keeps its own.",
)
def failed_fields(s):
    screen = screen_from(s, TABLE)
    expect.equal(failures(screen, FNM, "build_screen(table)(fnm)"), [], what="build_screen(table)(fnm)")
    expect.equal(failures(screen, CSM, "build_screen(table)(csm)"), ["pe"], what="build_screen(table)(csm)")
    expect.equal(failures(screen, CPM, "build_screen(table)(cpm)"), ["debt_to_equity"], what="build_screen(table)(cpm)")
    expect.equal(
        failures(screen, GRB, "build_screen(table)(grb)"), ["roe", "debt_to_equity"], what="build_screen(table)(grb)"
    )


@check(
    "build_screen: unknown figures fail, and the limit itself passes",
    category="edge",
    concept="py.closures",
    feedback="A field can be unknown in two ways: present with the value None, or missing from the "
    "company altogether. `company.get(field)` gives None for both. Both tests include their limit.",
)
def unknown_and_boundary(s):
    screen = screen_from(s, TABLE)
    expect.equal(
        failures(screen, HLD, "build_screen(table)(hld)"), ["roe", "pe"],
        what='build_screen(table)(hld), where hld["pe"] is None',
    )
    no_debt_figure = {"ticker": "LDR", "pe": 12.0, "roe": 0.15}
    expect.equal(
        failures(screen, no_debt_figure, "build_screen(table)(company)"), ["debt_to_equity"],
        what='build_screen(table)(company), where the company has no "debt_to_equity" key',
    )
    on_the_line = {"ticker": "TST", "pe": 15.0, "roe": 0.12, "debt_to_equity": 1.0}
    expect.equal(
        failures(screen, on_the_line, "build_screen(table)(company)"), [],
        what="build_screen(table)(company), where every figure sits exactly on its limit",
    )


@check(
    "build_screen: a mistake in the table raises ValueError when the screen is built",
    category="edge",
    concept="py.closures",
    feedback="A factory is the place to check its settings. The function it returns may not be called "
    "until an overnight run, so read and validate every row while building, before returning anything.",
)
def bad_table_fails_early(s):
    table = [
        {"field": "roe", "test": "at_least", "limit": 0.12},
        {"field": "pe", "test": "below", "limit": 15},
    ]
    expect.raises(
        ValueError, s.fn("build_screen"), table,
        what='build_screen(table), where one row has the test "below"',
    )


@check(
    "with_tally: the same verdicts, and a count of what was seen",
    concept="py.closures",
    feedback="`counting_screen` should call the screen it wraps, update counters that live in the "
    "enclosing call of `with_tally`, and return the screen's own list. Rebinding a number in an "
    "enclosing function needs `nonlocal`.",
)
def tally_counts(s):
    screen = screen_from(s, TABLE)
    counting_screen, tally = tallied(s, screen)
    expect.equal(
        use("tally()", tally), {"seen": 0, "passed": 0, "failed_on": {}}, what="tally() before any company is screened"
    )
    for company in UNIVERSE:
        expected = failures(screen, company, "build_screen(table)(company)")
        found = failures(counting_screen, company, "counting_screen(company)")
        expect.equal(found, expected, what=f"counting_screen({company['ticker'].lower()})")
    expect.equal(
        use("tally()", tally),
        {"seen": 10, "passed": 5, "failed_on": {"roe": 2, "pe": 3, "debt_to_equity": 2}},
        what="tally() after ten companies",
    )


@check(
    "shortlist: the passing tickers, best first, for any screen and any ranking",
    concept="py.sorting_keys",
    feedback="Keep the companies whose list of failures is empty, then order them with "
    "`sorted(..., key=rank_by, reverse=True)`. `rank_by` and `screen` are arguments: call them, "
    "whatever they are.",
)
def shortlist_ranked(s):
    screen = screen_from(s, TABLE)
    result = s.call("shortlist", UNIVERSE, screen, by_roe)
    expect.equal(result, ["SLP", "FNM", "STC", "MDO", "AMM"], what="shortlist(universe, screen, by_roe)")
    result = s.call("shortlist", UNIVERSE, screen, lambda company: company["dividend_yield"], top=3)
    expect.equal(
        result, ["AMM", "MDO", "STC"],
        what='shortlist(universe, screen, lambda company: company["dividend_yield"], top=3)',
    )

    def income_screen(company):
        return [] if company["dividend_yield"] >= 0.04 else ["dividend_yield"]

    result = s.call("shortlist", UNIVERSE, income_screen, by_roe)
    expect.equal(result, ["RVD", "MDO", "AMM"], what="shortlist(universe, income_screen, by_roe)")


@check(
    "shortlist: ties keep their order, top is honoured, and the list is left alone",
    category="edge",
    concept="py.pure_functions",
    feedback="`sorted(..., reverse=True)` keeps tied companies in the order given and returns a new "
    "list. `companies.sort()` would reorder the caller's list, and reversing an ascending sort flips ties.",
)
def shortlist_ties(s):
    screen = screen_from(s, TABLE)

    def same_for_all(company):
        return 1

    result = s.expect_no_mutation("shortlist", copy.deepcopy(UNIVERSE), screen, same_for_all)
    expect.equal(
        result, ["FNM", "SLP", "STC", "AMM", "MDO"],
        what="shortlist(universe, screen, rank_by), where rank_by gives every company the same number",
    )
    expect.equal(
        s.call("shortlist", UNIVERSE, screen, by_roe, top=50), ["SLP", "FNM", "STC", "MDO", "AMM"],
        what="shortlist(universe, screen, by_roe, top=50)",
    )
    expect.equal(s.call("shortlist", UNIVERSE, screen, by_roe, top=0), [], what="shortlist(universe, screen, by_roe, top=0)")


@check(
    "Every function has a docstring",
    category="quality",
    concept="py.higher_order",
    feedback="When a function returns a function, the docstring is the only place a reader learns what "
    "the returned function takes and gives back. Tobias asked for one on all three.",
)
def docstrings(s):
    for name in ["build_screen", "with_tally", "shortlist"]:
        s.fn(name)
        expect.true(s.has_docstring(name), f"`{name}` has no docstring. Say what it returns.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.closures",
    feedback="A hidden case edits the criteria table after the screen has been built: limits are "
    "changed, rows are added and removed. A closure that keeps hold of the table, or of its row dicts, "
    "sees every one of those edits. Take what the screen needs out of the table while building it. The "
    "case also uses two rows on the same field with different limits; each must keep its own.",
)
def table_edits(s):
    table = copy.deepcopy(TABLE)
    table.append({"field": "roe", "test": "at_most", "limit": 0.40})
    screen = screen_from(s, table, keep=True)
    before = [failures(screen, company, "the screen") for company in UNIVERSE]
    expect.equal(before[1], ["roe", "debt_to_equity"], what="the failures")
    too_good = {"ticker": "VRC", "pe": 12.0, "roe": 0.45, "debt_to_equity": 0.26}
    expect.equal(failures(screen, too_good, "the screen"), ["roe"], what="the failures")
    nothing_known = {"ticker": "NEW"}
    expect.equal(failures(screen, nothing_known, "the screen"), ["roe", "pe", "debt_to_equity", "roe"], what="the failures")
    table[0]["limit"] = 0.99
    table[1]["test"] = "at_least"
    table[2]["field"] = "dividend_yield"
    table.append({"field": "pe", "test": "at_most", "limit": 1})
    del table[3]
    after = [failures(screen, company, "the screen") for company in UNIVERSE]
    expect.equal(after, before, what="the failures after the table was edited")
    table.clear()
    expect.equal(failures(screen, GRB, "the screen"), ["roe", "debt_to_equity"], what="the failures")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.pure_functions",
    feedback="A hidden case wraps the same screen in two separate tallies and runs a shortlist through "
    "one of them. Each call of `with_tally` must own its counters, so counters kept at module level or "
    "shared between calls will be wrong. A counting screen also makes the number of calls visible: "
    "`shortlist` should ask the screen about each company exactly once. The plain screen itself must "
    "stay pure, giving the same answer however often it is asked.",
)
def tallies_isolated(s):
    screen = screen_from(s, TABLE)
    first_screen, first_tally = tallied(s, screen)
    second_screen, second_tally = tallied(s, screen)
    for company in UNIVERSE[:4]:
        failures(first_screen, company, "counting_screen(company)")
    failures(second_screen, GRB, "counting_screen(company)")
    expect.equal(
        use("tally()", first_tally), {"seen": 4, "passed": 1, "failed_on": {"roe": 2, "debt_to_equity": 1, "pe": 2}},
        what="the first tally",
    )
    expect.equal(
        use("tally()", second_tally), {"seen": 1, "passed": 0, "failed_on": {"roe": 1, "debt_to_equity": 1}},
        what="the second tally",
    )
    third_screen, third_tally = tallied(s, screen)
    result = s.call("shortlist", UNIVERSE, third_screen, by_roe, top=2)
    expect.equal(result, ["SLP", "FNM"], what="the shortlist")
    expect.equal(
        use("tally()", third_tally),
        {"seen": 10, "passed": 5, "failed_on": {"roe": 2, "pe": 3, "debt_to_equity": 2}},
        what="the tally after one shortlist",
    )
    for _ in range(3):
        expect.equal(failures(screen, HLD, "the screen"), ["roe", "pe"], what="the failures")

    def own_screen(company):
        return ["coverage"] if company["ticker"] in ("GRB", "CSM") else []

    fourth_screen, fourth_tally = tallied(s, own_screen)
    for company in UNIVERSE[:3]:
        failures(fourth_screen, company, "counting_screen(company)")
    expect.equal(
        use("tally()", fourth_tally), {"seen": 3, "passed": 1, "failed_on": {"coverage": 2}}, what="the tally"
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.higher_order",
    feedback="A hidden case screens on a figure that is exactly zero, uses a table with no rows, and "
    "shortlists from an empty universe. Zero is a known value, not a missing one, so test for None "
    "explicitly instead of relying on truthiness. A table with no criteria rejects nobody.",
)
def zero_and_empty(s):
    table = [
        {"field": "dividend_yield", "test": "at_most", "limit": 0.02},
        {"field": "dividend_yield", "test": "at_least", "limit": 0.0},
    ]
    screen = screen_from(s, table)
    expect.equal(failures(screen, HLD, "the screen"), [], what="the failures")
    expect.equal(failures(screen, AMM, "the screen"), ["dividend_yield"], what="the failures")
    losses = screen_from(s, [{"field": "roe", "test": "at_most", "limit": 0}])
    expect.equal(failures(losses, HLD, "the screen"), [], what="the failures")
    expect.equal(failures(losses, FNM, "the screen"), ["roe"], what="the failures")
    open_screen = screen_from(s, [])
    expect.equal(failures(open_screen, GRB, "the screen"), [], what="the failures")
    expect.equal(
        s.call("shortlist", UNIVERSE, open_screen, by_roe, top=3), ["CSM", "RVD", "SLP"], what="the shortlist"
    )
    expect.equal(s.call("shortlist", [], screen, by_roe), [], what="the shortlist")
