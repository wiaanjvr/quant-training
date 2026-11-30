from qcheck import check, expect

SPEC = (
    "Check each value's format specification: thousands separators and two decimal places for money, "
    "a percentage with two decimal places for the rate. The separators between the parts are ' | '."
)


@check("The example line is reproduced exactly", concept="py.fstrings", feedback=SPEC)
def example(s):
    s.expect_call(
        "fee_line",
        "Okafor Family Trust",
        40_000_000.0,
        0.0075,
        returns="Okafor Family Trust | assets 40,000,000.00 | fee 0.75% | due 300,000.00",
    )


@check(
    "The rate is shown as a percentage with two decimal places",
    concept="py.fstrings",
    feedback="The rate arrives as a decimal. The `%` format type converts it for display: it multiplies "
    "by 100 and appends the sign.",
)
def rate_as_percentage(s):
    s.expect_call(
        "fee_line",
        "Lindqvist Estate",
        1_250_000.0,
        0.0125,
        returns="Lindqvist Estate | assets 1,250,000.00 | fee 1.25% | due 15,625.00",
    )


@check("Amounts under a thousand have no separator", category="edge", concept="py.fstrings", feedback=SPEC)
def small_amounts(s):
    s.expect_call("fee_line", "M. Adeyemi", 950.0, 0.02, returns="M. Adeyemi | assets 950.00 | fee 2.00% | due 19.00")


@check("Cents are shown even when they are zero, and kept when they are not", category="numerical", concept="py.fstrings", feedback=SPEC)
def cents(s):
    s.expect_call(
        "fee_line",
        "Harcourt Pension Scheme",
        2_480_300.5,
        0.005,
        returns="Harcourt Pension Scheme | assets 2,480,300.50 | fee 0.50% | due 12,401.50",
    )


@check(
    "The function returns the line",
    category="quality",
    concept="py.fstrings",
    feedback="The caller decides whether the line is printed, emailed or written to a file. Return the "
    "string; do not print it.",
)
def returns_text(s):
    result, printed = s.call_with_output("fee_line", "Vale Charitable Foundation", 500_000.0, 0.01)
    expect.is_type(result, str, what="fee_line(...)")
    expect.true(printed == "", "`fee_line` printed something. It should only return the line.")
