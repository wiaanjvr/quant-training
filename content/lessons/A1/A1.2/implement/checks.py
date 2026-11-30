from qcheck import check, expect

WHITESPACE = (
    "`strip()` with no argument removes every kind of surrounding whitespace: spaces, tabs and newlines. "
    "Replacing spaces one kind at a time will always miss one."
)
PERCENT = (
    "The `%` format type multiplies by 100 and adds the percent sign itself. If your text is 100 times too "
    "large or has no sign, compare your spec with the table in the Understand tab."
)
RETURN_TEXT = (
    "`print` shows text on screen; `return` hands it back to the caller. A report can only be assembled "
    "from text that was returned."
)


@check('"  hlx.l " is cleaned to "HLX.L"', concept="py.string_methods")
def clean_basic(s):
    s.expect_call("clean_ticker", "  hlx.l ", returns="HLX.L")


@check("A ticker that is already clean comes back unchanged", category="edge", concept="py.string_methods")
def clean_already(s):
    s.expect_call("clean_ticker", "ORB.N", returns="ORB.N")


@check("Tabs and newlines are whitespace too", category="edge", concept="py.string_methods", feedback=WHITESPACE)
def clean_invisible(s):
    s.expect_call("clean_ticker", "\tvex.l\n", returns="VEX.L")


@check("1250000.5 is shown as 1,250,000.50", concept="py.fstrings")
def amount_basic(s):
    s.expect_call("format_amount", 1250000.5, returns="1,250,000.50")


@check(
    "A round amount still shows two decimals",
    category="edge",
    concept="py.fstrings",
    feedback="House style is two decimals on every amount, so that a column of figures lines up on the "
    "decimal point. `.2f` fixes the number of decimals; it does not merely cap it.",
)
def amount_round(s):
    s.expect_call("format_amount", 980.0, returns="980.00")


@check("0.0742 is shown as +7.42%", concept="py.fstrings", feedback=PERCENT)
def return_gain(s):
    s.expect_call("format_return", 0.0742, returns="+7.42%")


@check("A loss shows a minus sign", concept="py.fstrings", feedback=PERCENT)
def return_loss(s):
    s.expect_call("format_return", -0.0315, returns="-3.15%")


@check("Every function returns text", concept="py.strings", feedback=RETURN_TEXT)
def returns_text(s):
    for name, argument in [("clean_ticker", " kst "), ("format_amount", 12.5), ("format_return", 0.5)]:
        expect.is_type(s.call(name, argument), str, what=f"{name}({argument!r})")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.fstrings",
    feedback="A hidden case formats a negative amount, an amount with more than two decimals, a return "
    "above 100% and a return of exactly zero. A format spec handles all of these without special cases: "
    "check that yours carries the separators, the precision and the sign that the brief asks for.",
)
def hidden_numbers(s):
    s.expect_call("format_amount", -48250.5, returns="-48,250.50")
    s.expect_call("format_amount", 2500000.126, returns="2,500,000.13")
    s.expect_call("format_return", 1.5, returns="+150.00%")
    s.expect_call("format_return", 0.0, returns="+0.00%")
