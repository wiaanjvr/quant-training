import copy

from qcheck import CheckFailed, check, expect, short

FNM = {"ticker": "FNM", "pe": 14.2, "roe": 0.1437, "debt_to_equity": 0.57}
GRB = {"ticker": "GRB", "pe": 10.4, "roe": 0.0997, "debt_to_equity": 2.47}
CSM = {"ticker": "CSM", "pe": 36.9, "roe": 0.2799, "debt_to_equity": 0.15}
HLD = {"ticker": "HLD", "pe": None, "roe": -0.1735, "debt_to_equity": 0.46}
CPM = {"ticker": "CPM", "pe": 12.3, "roe": 0.1280, "debt_to_equity": 1.02}
SLP = {"ticker": "SLP", "pe": 13.3, "roe": 0.1479, "debt_to_equity": 0.31}
RVD = {"ticker": "RVD", "pe": 16.3, "roe": 0.1832, "debt_to_equity": 0.47}
STC = {"ticker": "STC", "pe": 10.0, "roe": 0.1357, "debt_to_equity": 0.64}
UNIVERSE = [FNM, GRB, CSM, HLD, CPM, SLP, RVD, STC]

CLOSURE = (
    "A factory such as `at_most` should define a function inside itself and return that function. The "
    "inner function uses `field` and `limit` from the call that created it, so every rule carries its own."
)


def build(s, what, name, *args):
    """Call one of the player's factories and insist that it hands back a function."""
    try:
        made = s.call(name, *args)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise
    expect.true(
        callable(made),
        f"`{what}` should return a function (a rule that can be called with a company), "
        f"but it returned {short(made)} ({type(made).__name__}).",
    )
    return made


def ask(rule, company, what):
    """Call a rule the player built, on a copy of the company, with a readable failure."""
    try:
        return rule(copy.deepcopy(company))
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001 - the player's rule may raise anything
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def verdict(rule, company, expected, what):
    answer = ask(rule, company, what)
    if answer is None:
        raise CheckFailed(
            f"`{what}` should give {expected}, but it gave None. Either the rule has no `return`, or it "
            "returns an expression such as `value and value <= limit`, which hands back `value` itself "
            "when `value` is None or zero."
        )
    expect.equal(answer, expected, what=what)


@check("at_most and at_least build rules with the limit inside them", concept="py.closures", feedback=CLOSURE)
def factories_basic(s):
    cheap = build(s, 'at_most("pe", 15)', "at_most", "pe", 15)
    verdict(cheap, FNM, True, 'at_most("pe", 15)(fnm)')
    verdict(cheap, CSM, False, 'at_most("pe", 15)(csm)')
    quality = build(s, 'at_least("roe", 0.12)', "at_least", "roe", 0.12)
    verdict(quality, RVD, True, 'at_least("roe", 0.12)(rvd)')
    verdict(quality, GRB, False, 'at_least("roe", 0.12)(grb)')


@check("A value exactly on the limit passes", category="edge", concept="py.closures")
def boundary(s):
    cheap = build(s, 'at_most("pe", 15)', "at_most", "pe", 15)
    verdict(cheap, {"ticker": "TST", "pe": 15.0}, True, 'at_most("pe", 15) on a P/E of 15.0')
    quality = build(s, 'at_least("roe", 0.12)', "at_least", "roe", 0.12)
    verdict(quality, {"ticker": "TST", "roe": 0.12}, True, 'at_least("roe", 0.12) on an ROE of 0.12')


@check(
    "An unknown figure fails the rule instead of raising",
    category="edge",
    concept="py.closures",
    feedback="`None <= 15` is a TypeError. Test for `None` before comparing, and return False: a company "
    "with no meaningful P/E has not shown that it is cheap.",
)
def unknown_fails(s):
    cheap = build(s, 'at_most("pe", 15)', "at_most", "pe", 15)
    verdict(cheap, HLD, False, 'at_most("pe", 15)(hld), where hld["pe"] is None')
    pricey = build(s, 'at_least("pe", 20)', "at_least", "pe", 20)
    verdict(pricey, HLD, False, 'at_least("pe", 20)(hld), where hld["pe"] is None')


@check(
    "Rules built one after another keep their own field and limit",
    concept="py.closures",
    feedback="Each call of the factory must create variables that belong to that one rule. If the limit "
    "lives anywhere shared, such as a module-level variable, every rule ends up applying the last one set.",
)
def own_settings(s):
    rules = [build(s, f'at_most("pe", {limit})', "at_most", "pe", limit) for limit in (10, 15, 20)]
    build(s, 'at_least("roe", 0.5)', "at_least", "roe", 0.5)
    build(s, 'at_most("debt_to_equity", 0.1)', "at_most", "debt_to_equity", 0.1)
    company = {"ticker": "TST", "pe": 12.0, "roe": 0.2, "debt_to_equity": 0.6}
    found = [ask(rule, company, "a rule built by at_most") for rule in rules]
    expect.equal(
        found,
        [False, True, True],
        what='[rule(company) for rule in (at_most("pe", 10), at_most("pe", 15), at_most("pe", 20))], for a P/E of 12',
    )


@check(
    "negate turns a rule into its opposite",
    concept="py.higher_order",
    feedback="`negate` takes a function and returns a new one. Return the inner function itself, "
    "`return opposite`, without brackets: calling it there would run it before there is any company to ask about.",
)
def negate_inverts(s):
    indebted = build(s, 'at_least("debt_to_equity", 1.0)', "at_least", "debt_to_equity", 1.0)
    not_indebted = build(s, "negate(indebted)", "negate", indebted)
    verdict(not_indebted, FNM, True, "negate(indebted)(fnm)")
    verdict(not_indebted, GRB, False, "negate(indebted)(grb)")
    back_again = build(s, "negate(negate(indebted))", "negate", not_indebted)
    verdict(back_again, GRB, True, "negate(negate(indebted))(grb)")


@check(
    "all_of is true only when every rule is true",
    concept="py.higher_order",
    feedback="`all_of` returns a new rule. When that rule is called with a company, it asks every rule in "
    "the list about that company. The built-in `all()` answers whether every item of a comprehension is true.",
)
def all_of_combines(s):
    quality = build(s, 'at_least("roe", 0.12)', "at_least", "roe", 0.12)
    cheap = build(s, 'at_most("pe", 15)', "at_most", "pe", 15)
    indebted = build(s, 'at_least("debt_to_equity", 1.0)', "at_least", "debt_to_equity", 1.0)
    wanted = build(s, "all_of([quality, cheap, negate(indebted)])", "all_of", [quality, cheap, build(s, "negate(indebted)", "negate", indebted)])
    verdict(wanted, FNM, True, "all_of([quality, cheap, negate(indebted)])(fnm)")
    verdict(wanted, CPM, False, "all_of([quality, cheap, negate(indebted)])(cpm), which is indebted")
    verdict(wanted, RVD, False, "all_of([quality, cheap, negate(indebted)])(rvd), which is not cheap")
    verdict(wanted, GRB, False, "all_of([quality, cheap, negate(indebted)])(grb), which is not quality")


@check("all_of with no rules passes every company", category="edge", concept="py.higher_order")
def all_of_empty(s):
    anything = build(s, "all_of([])", "all_of", [])
    verdict(anything, GRB, True, "all_of([])(grb)")


@check(
    "screen returns the passing tickers in the order given, for any rule including a lambda",
    concept="py.lambda",
    feedback="`screen` calls the rule once per company and collects, in a new list, the tickers of "
    "those that pass. It should work with any function of one company, whether you built it or the "
    "caller wrote a `lambda`.",
)
def screen_tickers(s):
    quality = build(s, 'at_least("roe", 0.12)', "at_least", "roe", 0.12)
    cheap = build(s, 'at_most("pe", 15)', "at_most", "pe", 15)
    indebted = build(s, 'at_least("debt_to_equity", 1.0)', "at_least", "debt_to_equity", 1.0)
    wanted = build(s, "all_of([...])", "all_of", [quality, cheap, build(s, "negate(indebted)", "negate", indebted)])
    result = s.expect_no_mutation("screen", copy.deepcopy(UNIVERSE), wanted)
    expect.equal(result, ["FNM", "SLP", "STC"], what="screen(universe, all_of([quality, cheap, negate(indebted)]))")
    result = s.call("screen", UNIVERSE, lambda company: company["roe"] > 0.18)
    expect.equal(result, ["CSM", "RVD"], what='screen(universe, lambda company: company["roe"] > 0.18)')
    expect.equal(s.call("screen", [], wanted), [], what="screen([], rule)")


@check(
    "Rules return True or False and leave the company unchanged",
    category="quality",
    concept="py.scope",
    feedback="A rule answers a yes-or-no question, so it should return a bool: a comparison, `not`, "
    "`all()` and `x is not None and ...` all produce one. It reads the company; it must not edit it.",
)
def bools_and_no_mutation(s):
    cheap = build(s, 'at_most("pe", 15)', "at_most", "pe", 15)
    indebted = build(s, 'at_least("debt_to_equity", 1.0)', "at_least", "debt_to_equity", 1.0)
    not_indebted = build(s, "negate(indebted)", "negate", indebted)
    both = build(s, "all_of([cheap, negate(indebted)])", "all_of", [cheap, not_indebted])
    labelled = [
        (cheap, 'at_most("pe", 15)'),
        (indebted, 'at_least("debt_to_equity", 1.0)'),
        (not_indebted, "negate(indebted)"),
        (both, "all_of([cheap, negate(indebted)])"),
    ]
    for rule, label in labelled:
        for company in (FNM, GRB, HLD):
            given = copy.deepcopy(company)
            try:
                answer = rule(given)
            except Exception as exc:  # noqa: BLE001
                raise CheckFailed(f"`{label}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
            expect.true(
                isinstance(answer, bool),
                f"`{label}` should return True or False, but for {company['ticker']} it returned "
                f"{short(answer)} ({type(answer).__name__}).",
            )
            expect.true(given == company, f"`{label}` changed the company it was given.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.higher_order",
    feedback="A hidden case uses a figure that is exactly zero, a negative figure, and rules nested "
    "inside other rules. Zero is a known value, not a missing one, so test for `None` explicitly instead "
    "of relying on truthiness. A combined rule is a rule like any other: it must work wherever a rule is "
    "accepted, including inside another `all_of` or `negate`.",
)
def zero_and_nesting(s):
    no_dividend = {"ticker": "ALD", "dividend_yield": 0.0, "roe": 0.1338, "pe": 18.0}
    low_yield = build(s, "at_most(...)", "at_most", "dividend_yield", 0.02)
    verdict(low_yield, no_dividend, True, "the rule")
    pays_nothing_or_more = build(s, "at_least(...)", "at_least", "dividend_yield", 0.0)
    verdict(pays_nothing_or_more, no_dividend, True, "the rule")
    profitable = build(s, "at_least(...)", "at_least", "roe", 0.0)
    verdict(profitable, HLD, False, "the rule")
    cheap = build(s, "at_most(...)", "at_most", "pe", 15)
    quality = build(s, "at_least(...)", "at_least", "roe", 0.12)
    inner = build(s, "all_of(...)", "all_of", [cheap, quality])
    outer = build(s, "all_of(...)", "all_of", [inner, build(s, "negate(...)", "negate", build(s, "all_of(...)", "all_of", [low_yield]))])
    verdict(outer, {"ticker": "STC", "pe": 10.0, "roe": 0.1357, "dividend_yield": 0.0378}, True, "the nested rule")
    verdict(outer, {"ticker": "AMM", "pe": 8.6, "roe": 0.1229, "dividend_yield": 0.0100}, False, "the nested rule")
    everything = build(s, "all_of([])", "all_of", [])
    expect.equal(s.call("screen", UNIVERSE, everything), [c["ticker"] for c in UNIVERSE], what="the screen")
    odd_one_out = build(s, "negate(...)", "negate", lambda company: company["ticker"] != "HLD")
    expect.equal(s.call("screen", UNIVERSE, odd_one_out), ["HLD"], what="the screen")
