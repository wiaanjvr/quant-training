from qcheck import check, expect

DECIMAL = (
    "The firm calculates in decimals: 7.42% is 0.0742. A percentage read from text has to be converted at "
    "the moment it is parsed, or every calculation downstream is 100 times out."
)


@check('parse_amount("USD 1,250,000.50") is the float 1250000.5', concept="py.string_methods")
def amount_basic(s):
    value = s.call("parse_amount", "USD 1,250,000.50")
    expect.is_type(value, float, what='parse_amount("USD 1,250,000.50")')
    expect.close(value, 1250000.5, tol=1e-9, what='parse_amount("USD 1,250,000.50")')


@check('restate_amount(" usd 1250000.5") is "USD 1,250,000.50"', concept="py.fstrings")
def restate_basic(s):
    s.expect_call("restate_amount", " usd 1250000.5", returns="USD 1,250,000.50")


@check("An amount already in house style is left as it is", category="edge", concept="py.fstrings")
def restate_already(s):
    s.expect_call("restate_amount", "GBP 980.00", returns="GBP 980.00")


@check('parse_return("+7.42%") is 0.0742', concept="py.string_methods", feedback=DECIMAL)
def return_gain(s):
    s.expect_call("parse_return", "+7.42%", returns=0.0742, tol=1e-12)


@check('parse_return("-3.15%") is -0.0315', concept="py.string_methods", feedback=DECIMAL)
def return_loss(s):
    s.expect_call("parse_return", "-3.15%", returns=-0.0315, tol=1e-12)


@check('mask_account("4471 0093 2268") is "********2268"', concept="py.strings")
def mask_basic(s):
    s.expect_call("mask_account", "4471 0093 2268", returns="********2268")


@check(
    "The mask is as long as the account number without its spaces",
    category="edge",
    concept="py.strings",
    feedback="The number of asterisks is not a constant. It depends on how many characters the "
    "space-free account number has, which `len()` will tell you.",
)
def mask_long(s):
    s.expect_call("mask_account", "GB29 NWBK 6016 1331 9268 19", returns="*" * 18 + "6819")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.string_methods",
    feedback="A hidden case reads amounts in other currencies with whitespace around the text, several "
    "spaces after the currency code, a negative amount, and an amount with no separators or decimals. "
    "Work out what the text looks like after each cleaning step: once it is stripped, the currency code "
    "is always its first three characters.",
)
def hidden_amounts(s):
    s.expect_call("parse_amount", " zar 23,400,000.00 ", returns=23400000.0, tol=1e-9)
    s.expect_call("parse_amount", "EUR -48,250.75", returns=-48250.75, tol=1e-9)
    s.expect_call("parse_amount", "USD   1000", returns=1000.0, tol=1e-9)
    s.expect_call("restate_amount", "eur -48,250.75 ", returns="EUR -48,250.75")
    s.expect_call("restate_amount", "Zar 23400000", returns="ZAR 23,400,000.00")
    s.expect_call("restate_amount", "USD 1,000.126", returns="USD 1,000.13")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="py.fstrings",
    feedback="A hidden case parses percentages with whitespace around the number and before the percent "
    "sign, a return of zero and a return above 100%. The result is always a decimal: 12.5% is 0.125.",
)
def hidden_returns(s):
    s.expect_call("parse_return", " 12.5 % ", returns=0.125, tol=1e-12)
    s.expect_call("parse_return", "0%", returns=0.0, tol=1e-12)
    s.expect_call("parse_return", "+150%", returns=1.5, tol=1e-12)
    s.expect_call("parse_return", "-0.05%\n", returns=-0.0005, tol=1e-12)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.strings",
    feedback="A hidden case masks account numbers of different lengths, some written without spaces and "
    "one that is only four characters long. Count from the length of the space-free number; do not "
    "assume a fixed number of characters or groups.",
)
def hidden_masks(s):
    s.expect_call("mask_account", "00123456", returns="****3456")
    s.expect_call("mask_account", "9921", returns="9921")
    s.expect_call("mask_account", " CH93 0076 2011 6238 5295 7 ", returns="*" * 17 + "2957")
