from qcheck import check, expect

BOOK = {"HLX": 420_000, "ORB": 310_000, "VEX": 150_000, "KST": 90_000, "MRN": 30_000}
SHUFFLED = {"MRN": 30_000, "KST": 90_000, "HLX": 420_000, "VEX": 150_000, "ORB": 310_000}
COVERAGE = ["HLX", "ORB", "KST", "TRN", "HLX"]


@check(
    "uncovered lists what is held but not covered, alphabetically",
    concept="py.sets",
    feedback="A set has no order of its own. `sorted()` turns it into the alphabetical list the "
    "specification asks for.",
)
def uncovered_basic(s):
    s.expect_call("uncovered", BOOK, COVERAGE, returns=["MRN", "VEX"])


@check(
    "A fully covered book has nothing uncovered",
    category="edge",
    concept="py.sets",
    feedback="The answer is a list in every case, including the case where it is empty.",
)
def uncovered_none(s):
    s.expect_call("uncovered", {"HLX": 420_000, "ORB": 310_000}, COVERAGE, returns=[])


@check(
    "Three of the five positions are covered: 0.6",
    concept="py.sets",
    feedback="Count the names that are both held and covered, and divide by the number of positions "
    "held. The coverage list is not a list of this book's holdings.",
)
def share_basic(s):
    s.expect_call("coverage_share", BOOK, COVERAGE, returns=0.6, tol=1e-12)


@check(
    "top_two returns the two largest tickers as a tuple, largest first",
    concept="py.tuples",
    feedback="A result that always has exactly two items in a fixed order is a record, and records are "
    "tuples. `tuple(a_list)` converts.",
)
def top_two_basic(s):
    s.expect_call("top_two", BOOK, returns=("HLX", "ORB"))


@check(
    "top_two does not depend on the order of the book",
    category="edge",
    concept="py.dicts",
    feedback="A dictionary's order is the order its keys were added, not the order of their values. "
    "Rank the tickers by market value explicitly.",
)
def top_two_shuffled(s):
    s.expect_call("top_two", SHUFFLED, returns=("HLX", "ORB"))


@check("A largest weight of 0.42 breaches a limit of 0.40", concept="fin.portfolio_weights")
def breach_true(s):
    s.expect_call("breaches_limit", BOOK, 0.40, returns=True)


@check(
    "A largest weight of 0.42 is inside a limit of 0.45",
    concept="fin.portfolio_weights",
    feedback="The question has a yes-or-no answer, so the function returns True or False. A comparison "
    "between the largest weight and the limit already evaluates to one of them.",
)
def breach_false(s):
    s.expect_call("breaches_limit", BOOK, 0.45, returns=False)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.sets",
    feedback="A hidden case uses a coverage list with the same ticker repeated several times and with "
    "tickers the book does not hold, and another that is empty. Only names that are both held and "
    "covered count, and each counts once: the length of the coverage list tells you nothing.",
)
def hidden_coverage(s):
    book = {"BRY": 120_000, "TRN": 240_000, "KST": 260_000, "ORB": 180_000}
    coverage = ["KST", "KST", "KST", "ZTA", "QRX", "HLX"]
    s.expect_call("coverage_share", book, coverage, returns=0.25, tol=1e-12)
    s.expect_call("uncovered", book, coverage, returns=["BRY", "ORB", "TRN"])
    s.expect_call("coverage_share", book, [], returns=0.0, tol=1e-12)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.portfolio_weights",
    feedback="A hidden case has a largest position sitting exactly at the limit, books whose market "
    "values are floats, and a single-position book for `breaches_limit`. 'Exceeds' means strictly "
    "greater than: a position at the limit is inside it.",
)
def hidden_limits(s):
    s.expect_call("breaches_limit", {"HLX": 500_000, "ORB": 300_000, "VEX": 200_000}, 0.5, returns=False)
    s.expect_call("breaches_limit", {"HLX": 500_001, "ORB": 300_000, "VEX": 199_999}, 0.5, returns=True)
    s.expect_call("breaches_limit", {"GLB": 55_000.0}, 0.99, returns=True)
    s.expect_call("top_two", {"GLB": 15_006.25, "HLX": 126_750.0, "ORB": 98_400.5}, returns=("HLX", "ORB"))


@check(
    "Hidden check",
    hidden=True,
    category="quality",
    concept="py.lists",
    feedback="A hidden case checks that the book and the coverage list you were given are unchanged "
    "afterwards. If you sort, remove or assign anything, do it to a copy, or use a function such as "
    "`sorted` that returns something new.",
)
def hidden_inputs_unchanged(s):
    coverage = ["TRN", "HLX", "ORB", "KST", "HLX"]
    s.expect_no_mutation("uncovered", dict(SHUFFLED), list(coverage))
    s.expect_no_mutation("coverage_share", dict(SHUFFLED), list(coverage))
    s.expect_no_mutation("top_two", dict(SHUFFLED))
    s.expect_no_mutation("breaches_limit", dict(SHUFFLED), 0.4)
