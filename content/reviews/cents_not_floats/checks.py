from qcheck import check, expect

TRUNCATION = (
    "The product of a float and 100 can land just below the whole number you expect. Chopping off the "
    "decimals then loses a cent; going to the nearest whole number does not."
)


@check("19.99 is 1999 cents", concept="py.float_precision", feedback=TRUNCATION)
def the_payment_that_went_wrong(s):
    s.expect_call("to_cents", 19.99, returns=1999)


@check("0.29 is 29 cents", concept="py.float_precision", feedback=TRUNCATION)
def small_amount(s):
    s.expect_call("to_cents", 0.29, returns=29)


@check("A whole amount converts exactly", concept="py.float_precision")
def whole_amount(s):
    s.expect_call("to_cents", 250.0, returns=25000)


@check(
    "The result is an int",
    category="quality",
    concept="py.float_precision",
    feedback="A count of cents is a whole number and should have a whole-number type. `round()` with a "
    "single argument returns an int.",
)
def result_is_int(s):
    expect.is_type(s.call("to_cents", 12.5), int, what="to_cents(12.5)")


@check("A refund of -4.35 is -435 cents", category="edge", concept="py.float_precision", feedback=TRUNCATION)
def refund(s):
    s.expect_call("to_cents", -4.35, returns=-435)


@check("A seven-figure amount keeps its last cent", category="numerical", concept="py.float_precision", feedback=TRUNCATION)
def large_amount(s):
    s.expect_call("to_cents", 1_234_567.89, returns=123_456_789)
