from qcheck import CheckFailed, check, expect

PACK = [
    {"ticker": "HLX", "weight": 0.12, "return_1y": 0.18, "pe": 14.2, "prices": [100.0, 104.0, 112.0, 90.0, 118.0, 109.0]},
    {"ticker": "ORB", "weight": 0.31, "return_1y": -0.04, "pe": 9.8, "prices": [50.0, 52.0, 51.0, 48.0]},
    {"ticker": "VHG", "weight": 0.07, "return_1y": 0.26, "pe": 31.5, "prices": [20.0, 24.0, 23.0, 27.0, 30.0]},
    {"ticker": "KDR", "weight": 0.27, "return_1y": 0.09, "pe": None, "prices": [80.0]},
    {"ticker": "TMS", "weight": 0.23, "return_1y": 0.02, "pe": 18.0, "prices": [10.0, 12.5, 10.0, 11.0]},
]


def by_weight(holding):
    return holding["weight"]


def by_pe(holding):
    return holding["pe"]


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


@check("rank_by: orders by any measure, in either direction", concept="py.sorting_keys")
def rank_measure(s):
    what = "rank_by(pack, by_weight)"
    result = run(s, what, "rank_by", PACK, by_weight)
    expect.equal(names(result, what), ["ORB", "KDR", "TMS", "HLX", "VHG"], what=f"the tickers of {what}")
    what = 'rank_by(pack, lambda holding: holding["return_1y"], descending=False)'
    result = run(s, what, "rank_by", PACK, lambda holding: holding["return_1y"], descending=False)
    expect.equal(names(result, what), ["ORB", "TMS", "KDR", "HLX", "VHG"], what=f"the tickers of {what}")


@check(
    "rank_by: a holding whose measure is None is left out",
    category="edge",
    concept="py.comprehensions",
    feedback="None cannot be ordered against a number, and treating it as zero would rank a company "
    "with no meaningful P/E as the cheapest. Remove such holdings before sorting.",
)
def rank_skips_none(s):
    what = "rank_by(pack, by_pe)"
    result = run(s, what, "rank_by", PACK, by_pe)
    expect.equal(names(result, what), ["VHG", "TMS", "HLX", "ORB"], what=f"the tickers of {what}")


@check(
    "rank_by leaves the list it was given unchanged",
    category="quality",
    concept="py.scope",
    feedback="The committee passes the same list to every ranking. Sort into a new list; do not "
    "reorder, shorten or edit the one you were handed.",
)
def rank_no_mutation(s):
    unchanged(s, "rank_by(pack, by_pe)", "rank_by", [dict(holding) for holding in PACK], by_pe)


@check("max_drawdown_of: a negative decimal, 0.0 for no fall, None for too few prices", concept="fin.drawdown")
def drawdown_measure(s):
    hlx, _, vhg, kdr, tms = PACK
    expect.close(run(s, "max_drawdown_of(hlx)", "max_drawdown_of", hlx), 90.0 / 112.0 - 1, tol=1e-12, what="max_drawdown_of(hlx)")
    expect.close(run(s, "max_drawdown_of(tms)", "max_drawdown_of", tms), -0.2, tol=1e-12, what="max_drawdown_of(tms)")
    rising = {"ticker": "SLT", "prices": [10.0, 11.0, 11.0, 12.5]}
    expect.close(run(s, "max_drawdown_of(rising)", "max_drawdown_of", rising), 0.0, what="max_drawdown_of(rising)")
    expect.equal(run(s, "max_drawdown_of(kdr)", "max_drawdown_of", kdr), None, what="max_drawdown_of(kdr)")
    no_history = {"ticker": "PYR", "prices": []}
    expect.equal(run(s, "max_drawdown_of(no_history)", "max_drawdown_of", no_history), None, what="max_drawdown_of(no_history)")


@check("ranking_lines: position, ticker and percentage", concept="py.fstrings")
def lines_format(s):
    what = "ranking_lines(pack, by_weight, top=2)"
    result = run(s, what, "ranking_lines", PACK, by_weight, top=2)
    expect.is_type(result, list, what=what)
    expect.equal(result, ["1. ORB 31.0%", "2. KDR 27.0%"], what=what)


@check("ranking_lines: five lines by default, and descending is passed on", concept="py.default_args")
def lines_defaults(s):
    seven = PACK + [
        {"ticker": "PYR", "weight": 0.04, "return_1y": 0.31, "pe": 44.0, "prices": [5.0, 6.0]},
        {"ticker": "SLT", "weight": 0.02, "return_1y": 0.05, "pe": 12.5, "prices": [9.0, 9.5]},
    ]
    what = "ranking_lines(seven_holdings, by_weight)"
    result = run(s, what, "ranking_lines", seven, by_weight)
    expect.is_type(result, list, what=what)
    expect.equal(len(result), 5, what=f"len({what})")
    what = "ranking_lines(seven_holdings, by_weight, descending=False)"
    result = run(s, what, "ranking_lines", seven, by_weight, descending=False)
    expect.is_type(result, list, what=what)
    expect.true(len(result) > 0, f"`{what}` returned no lines.")
    expect.equal(result[0], "1. SLT 2.0%", what=f"{what}[0]")


@check(
    "Every function has a docstring",
    category="quality",
    concept="py.functions",
    feedback="A docstring is the function's contract: what it returns and in what units. Eleanor asked "
    "for one on every function, and Tobias checks.",
)
def docstrings(s):
    for name in ["rank_by", "max_drawdown_of", "ranking_lines"]:
        s.fn(name)
        expect.true(s.has_docstring(name), f"`{name}` has no docstring. Say what it returns, and in what units.")


@check(
    "rank_by ranks six thousand holdings in a fraction of a second",
    category="efficiency",
    concept="py.sorting_keys",
    feedback="`sorted` orders a list using one call to the key per item. Repeatedly searching the "
    "remaining holdings for the next best one compares everything with everything.",
)
def rank_scales(s):
    many = []
    for number in range(6_000):
        many.append({"ticker": f"T{number:04d}", "weight": ((number * 7919) % 6_007) / 6_007})
    elapsed = s.seconds("rank_by", many, by_weight, repeat=1)
    expect.true(
        elapsed < 0.25,
        f"`rank_by` took {elapsed:.2f} seconds on 6,000 holdings. `sorted` needs a few thousandths.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.sorting_keys",
    feedback="A hidden case ranks holdings that tie, in both directions, ranks the same pack twice, and "
    "ranks an empty pack. Tied holdings keep the order they were given whichever way the ranking runs, "
    "and a second call must not remember the first.",
)
def ties_and_repeats(s):
    tied = [
        {"ticker": "HLX", "weight": 0.20},
        {"ticker": "ORB", "weight": 0.30},
        {"ticker": "VHG", "weight": 0.20},
        {"ticker": "KDR", "weight": 0.30},
    ]
    result = run(s, "rank_by(...)", "rank_by", tied, by_weight)
    expect.equal(names(result, "rank_by(...)"), ["ORB", "KDR", "HLX", "VHG"], what="the ranking")
    result = run(s, "rank_by(...)", "rank_by", tied, by_weight, descending=False)
    expect.equal(names(result, "rank_by(...)"), ["HLX", "VHG", "ORB", "KDR"], what="the ranking")
    again = run(s, "rank_by(...)", "rank_by", tied, by_weight)
    expect.equal(names(again, "rank_by(...)"), ["ORB", "KDR", "HLX", "VHG"], what="the second ranking")
    expect.equal(run(s, "rank_by([], ...)", "rank_by", [], by_weight), [], what="ranking an empty pack")
    expect.equal(run(s, "ranking_lines([], ...)", "ranking_lines", [], by_weight), [], what="the lines for an empty pack")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.functions",
    feedback="A hidden case hands your own drawdown measure to `ranking_lines`. The measure is negative "
    "for every holding and not meaningful for some. The lines must come from the ranking, so a holding "
    "with no meaningful measure never appears, a negative percentage keeps its sign, and asking for "
    "more lines than there are ranked holdings returns the ones that exist.",
)
def composed_with_drawdown(s):
    measure = s.fn("max_drawdown_of")
    result = run(s, "ranking_lines(...)", "ranking_lines", PACK, measure)
    expect.is_type(result, list, what="ranking_lines(...)")
    expect.equal(result, ["1. VHG -4.2%", "2. ORB -7.7%", "3. HLX -19.6%", "4. TMS -20.0%"], what="the lines")
    result = run(s, "ranking_lines(...)", "ranking_lines", PACK, measure, top=1, descending=False)
    expect.equal(result, ["1. TMS -20.0%"], what="the lines")
