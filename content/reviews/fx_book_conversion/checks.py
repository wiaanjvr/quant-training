from qcheck import check, expect


def london_book():
    return {"GRB": 5000.0, "HBR": 250.0, "CFA": 1200.0, "BWS": 1200.0}


@check("to_base converts every value", concept="py.comprehensions")
def converts(s):
    s.expect_call(
        "to_base", london_book(), 1.25, returns={"GRB": 6250.0, "HBR": 312.5, "CFA": 1500.0, "BWS": 1500.0}
    )


@check("An empty book converts to an empty dict", category="edge", concept="py.comprehensions")
def empty_book(s):
    s.expect_call("to_base", {}, 1.25, returns={})
    s.expect_call("large_positions", {}, 1000.0, returns=[])


@check("large_positions keeps values at or above the threshold, in alphabetical order", concept="py.comprehensions")
def large(s):
    s.expect_call("large_positions", london_book(), 1200.0, returns=["BWS", "CFA", "GRB"])
    s.expect_call("large_positions", london_book(), 1200.01, returns=["GRB"])


@check(
    "The book passed in is not changed",
    category="quality",
    concept="py.comprehensions",
    feedback="Build a new dict. Assigning converted values back into `values` changes the custodian's "
    "figures for everyone who reads them afterwards.",
)
def pure(s):
    result = s.expect_no_mutation("to_base", london_book(), 1.31)
    expect.is_type(result, dict, what="to_base(values, 1.31)")
    result = s.expect_no_mutation("large_positions", london_book(), 1000.0)
    expect.is_type(result, list, what="large_positions(values, 1000.0)")


@check(
    "Each function is written as a comprehension",
    category="quality",
    concept="py.comprehensions",
    feedback="The request is for comprehensions specifically: one expression that states what the new "
    "collection contains, with no `for` statement and no `append`.",
)
def written_as_comprehensions(s):
    for name in ("to_base", "large_positions"):
        expect.true(s.uses_comprehension(within=name), f"`{name}` does not contain a comprehension.")
        expect.true(not s.uses_loop(within=name), f"`{name}` still uses a `for` or `while` statement.")
