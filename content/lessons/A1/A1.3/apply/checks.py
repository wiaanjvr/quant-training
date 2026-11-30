from qcheck import check, expect

OKAFOR = {"HLX": 420_000, "ORB": 310_000, "VEX": 150_000, "KST": 90_000, "MRN": 30_000}
SHUFFLED = {"MRN": 30_000, "KST": 90_000, "HLX": 420_000, "VEX": 150_000, "ORB": 310_000}
LINDQVIST = {"KST": 260_000, "TRN": 240_000, "ORB": 180_000, "BRY": 120_000}

ORDER = (
    "A dictionary keeps its keys in the order they were added, which says nothing about the size of their "
    "values. Rank by value explicitly: `max` and `sorted` both accept `key=`, and `sorted` can order the "
    "values themselves."
)
COPY = (
    "A what-if must never alter the book of record. Assigning into the dictionary you were given changes "
    "the caller's own object; make an independent copy with `dict(holdings)` first and change the copy."
)


@check("book_summary reproduces the line in the brief", concept="py.dicts")
def summary_basic(s):
    s.expect_call("book_summary", OKAFOR, returns="Positions: 5 | Total: 1,000,000.00 | Largest: HLX 42.0%")


@check("The answers do not depend on the order of the book", category="edge", concept="py.dicts", feedback=ORDER)
def order_independent(s):
    s.expect_call("book_summary", SHUFFLED, returns="Positions: 5 | Total: 1,000,000.00 | Largest: HLX 42.0%")
    s.expect_call("book_summary", LINDQVIST, returns="Positions: 4 | Total: 800,000.00 | Largest: KST 32.5%")
    s.expect_call("top_weight", SHUFFLED, 2, returns=0.73, tol=1e-12)


@check("top_weight: the largest position is 0.42 and the top three are 0.88", concept="fin.portfolio_weights")
def top_basic(s):
    s.expect_call("top_weight", OKAFOR, 1, returns=0.42, tol=1e-12)
    s.expect_call("top_weight", OKAFOR, 3, returns=0.88, tol=1e-12)


@check(
    "Asking for more positions than the book holds gives the whole book",
    category="edge",
    concept="py.lists",
    feedback="A slice that runs past the end of a list returns what is there and does not fail, so this "
    "case needs no special handling.",
)
def top_all(s):
    s.expect_call("top_weight", OKAFOR, 10, returns=1.0, tol=1e-12)


@check("common_holdings lists what both books hold, alphabetically", concept="py.sets")
def common_basic(s):
    s.expect_call("common_holdings", OKAFOR, LINDQVIST, returns=["KST", "ORB"])


@check(
    "Books with nothing in common share an empty list",
    category="edge",
    concept="py.sets",
    feedback="The answer is a list in every case, so that whoever calls the function can treat the result "
    "the same way whether or not anything is shared. `sorted()` of an empty set is an empty list.",
)
def common_none(s):
    s.expect_call("common_holdings", OKAFOR, {"TRN": 240_000, "BRY": 120_000}, returns=[])


@check("with_purchase adds a new position", concept="py.dicts")
def purchase_new(s):
    expected = dict(OKAFOR)
    expected["TRN"] = 250_000
    s.expect_call("with_purchase", OKAFOR, "TRN", 250_000, returns=expected)


@check(
    "Buying more of an existing holding adds to its value",
    category="edge",
    concept="py.dicts",
    feedback="The new value of the position is what the book already holds for that ticker, or zero if it "
    "holds none, plus the amount bought. `.get(ticker, 0)` gives you the first part in both cases.",
)
def purchase_existing(s):
    expected = dict(OKAFOR)
    expected["HLX"] = 500_000
    s.expect_call("with_purchase", OKAFOR, "HLX", 80_000, returns=expected)


@check("The book of record is never changed", category="quality", concept="py.dicts", feedback=COPY)
def book_of_record(s):
    s.expect_no_mutation("with_purchase", dict(OKAFOR), "TRN", 250_000)
    s.expect_no_mutation("with_purchase", dict(OKAFOR), "HLX", 80_000)
    s.expect_no_mutation("top_weight", dict(SHUFFLED), 3)
    s.expect_no_mutation("book_summary", dict(SHUFFLED))


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.portfolio_weights",
    feedback="A hidden case uses an empty book for a first purchase, a book with a single position, a "
    "request for the top zero positions, and the two books passed in the other order. Slices, `sum` and "
    "`.get` with a default all behave sensibly at these extremes if you let them.",
)
def hidden_extremes(s):
    s.expect_call("with_purchase", {}, "TRN", 250_000, returns={"TRN": 250_000})
    s.expect_call("book_summary", {"GLB": 55_000.0}, returns="Positions: 1 | Total: 55,000.00 | Largest: GLB 100.0%")
    s.expect_call("top_weight", {"GLB": 55_000.0}, 1, returns=1.0, tol=1e-12)
    s.expect_call("top_weight", OKAFOR, 0, returns=0.0, tol=1e-12)
    s.expect_call("common_holdings", LINDQVIST, OKAFOR, returns=["KST", "ORB"])
