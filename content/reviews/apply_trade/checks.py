from qcheck import check, expect


def book():
    return {"ALD": 100, "NGB": 50, "MSG": 400}


@check("Buying more of a held share adds to the position", concept="py.dicts")
def buy_existing(s):
    s.expect_call("apply_trade", book(), "ALD", 25, returns={"ALD": 125, "NGB": 50, "MSG": 400})


@check(
    "A ticker not yet held is added to the book",
    category="edge",
    concept="py.dicts",
    feedback="Reading a key that is not in a dict with square brackets raises a KeyError. There is a "
    "dict method that returns a default instead.",
)
def buy_new(s):
    s.expect_call("apply_trade", book(), "DVR", 300, returns={"ALD": 100, "NGB": 50, "MSG": 400, "DVR": 300})


@check("A sale reduces the position", concept="py.dicts")
def sell(s):
    s.expect_call("apply_trade", book(), "MSG", -150, returns={"ALD": 100, "NGB": 50, "MSG": 250})


@check("A position sold to zero stays in the book", category="edge", concept="py.dicts")
def sell_out(s):
    s.expect_call("apply_trade", book(), "NGB", -50, returns={"ALD": 100, "NGB": 0, "MSG": 400})


@check(
    "The original book is not changed",
    category="quality",
    concept="py.dicts",
    feedback="Assigning into the dict you were given changes the caller's book as well: both names "
    "refer to the same dict. Make a copy first and change the copy.",
)
def original_untouched(s):
    holdings = book()
    result = s.expect_no_mutation("apply_trade", holdings, "ALD", 25)
    expect.is_type(result, dict, what='apply_trade(holdings, "ALD", 25)')
    expect.true(result is not holdings, "`apply_trade` returned the very dict it was given. Return a new one.")
