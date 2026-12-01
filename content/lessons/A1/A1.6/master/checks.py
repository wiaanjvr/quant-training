import ast

from qcheck import CheckFailed, check, expect, short

HOLDINGS = {"ALD": 400, "DNP": 250, "BWS": 1500}
CASH = 10_000.0


def order(ticker, side, quantity, price):
    return {"ticker": ticker, "side": side, "quantity": quantity, "price": price}


def describe(line, holdings, cash):
    """The call as the player would type it."""
    fields = ", ".join(f'"{key}": "{line[key]}"' for key in ["ticker", "side", "quantity", "price"])
    account = ", ".join(f'"{ticker}": {shares}' for ticker, shares in holdings.items())
    return f"check_order({{{fields}}}, {{{account}}}, {cash})"


def refusal(s, line, holdings, cash, quote=None):
    """The order must be refused with a ValueError. Returns the message, optionally requiring a value in it."""
    what = describe(line, holdings, cash)
    message = str(expect.raises(ValueError, s.fn("check_order"), dict(line), dict(holdings), cash, what=what))
    if quote is not None:
        expect.true(
            quote.lower() in message.lower(),
            f"`{what}` raised ValueError with the message {message!r}. The message should include the "
            f"value that broke the rule, {quote!r}.",
        )
    return message


def passes(s, line, holdings, cash):
    """The order must be accepted. Returns the clean order, describing the call as the player would type it."""
    what = describe(line, holdings, cash)
    try:
        result = s.call("check_order", line, holdings, cash)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise
    expect.is_type(result, dict, what=what)
    return result


def sheet(result, what):
    """Check the shape of what run_orders gave back."""
    expect.is_type(result, dict, what=what)
    for key in ["accepted", "rejected", "holdings", "cash"]:
        expect.true(key in result, f'`{what}` should return a dict with the key "{key}"; its keys are {short(sorted(result))}.')
    expect.is_type(result["accepted"], list, what=f'{what}["accepted"]')
    expect.is_type(result["rejected"], list, what=f'{what}["rejected"]')
    expect.is_type(result["holdings"], dict, what=f'{what}["holdings"]')
    for item in result["accepted"]:
        expect.true(
            isinstance(item, dict) and "ticker" in item and "side" in item,
            f'`{what}["accepted"]` should contain the clean orders, but one of its items is {short(item)}.',
        )
    for item in result["rejected"]:
        expect.true(
            isinstance(item, (tuple, list)) and len(item) == 2 and isinstance(item[1], str),
            f'Each entry of `{what}["rejected"]` should be a `(line, reason)` tuple with the reason as '
            f"text, but one of them is {short(item)}.",
        )
    return result


def expect_account(result, holdings, cash, what):
    """Holdings match ticker by ticker (a sold-out ticker may be absent or zero), and so does the cash."""
    for ticker in sorted(set(holdings) | set(result["holdings"])):
        expect.equal(
            result["holdings"].get(ticker, 0), holdings.get(ticker, 0), what=f'the {ticker} shares in {what}["holdings"]'
        )
    expect.close(result["cash"], cash, tol=1e-6, what=f'{what}["cash"]')


def hides_a_bug(s, helper, caller, *args):
    """Swap `helper` for a version with a bug in it and call `caller`.

    Returns "stopped" if the bug surfaced, "hidden" if the caller carried on, "not called" if it never used the helper.
    """
    s.fn(helper)
    calls = []

    def broken(*_args, **_kwargs):
        calls.append(1)
        raise TypeError("'<' not supported between instances of 'str' and 'int'")

    original = s.ns[helper]
    s.ns[helper] = broken
    try:
        try:
            s.fn(caller)(*args)
        except Exception:  # noqa: BLE001 - any exception escaping is the behaviour we want
            return "stopped"
        return "hidden" if calls else "not called"
    finally:
        s.ns[helper] = original


def catches_everything(s, within):
    for node in ast.walk(s._scope(within)):
        if isinstance(node, ast.ExceptHandler):
            if node.type is None:
                return True
            if isinstance(node.type, ast.Name) and node.type.id in ("Exception", "BaseException"):
                return True
    return False


@check("check_order: a valid line comes back clean and typed", concept="py.validation")
def clean_order(s):
    line = order(" ald ", "sell", "400", "66.43")
    result = passes(s, line, HOLDINGS, CASH)
    expect.equal(result, {"ticker": "ALD", "side": "SELL", "quantity": 400, "price": 66.43}, what=describe(line, HOLDINGS, CASH))
    expect.true(
        type(result["quantity"]) is int,
        f"The quantity of the clean order should be an int, but it is {short(result['quantity'])} "
        f"({type(result['quantity']).__name__}).",
    )
    expect.is_type(result["price"], float, what="the price of the clean order")
    line = order("QLN", " Buy", "50", "114.59")
    result = passes(s, line, HOLDINGS, CASH)
    expect.equal(result, {"ticker": "QLN", "side": "BUY", "quantity": 50, "price": 114.59}, what=describe(line, HOLDINGS, CASH))


@check(
    "check_order: a malformed side, quantity or price raises ValueError that includes the value",
    concept="py.validation",
    feedback="Each rule is a guard clause that raises before the next rule is reached. `int()` and "
    "`float()` raise ValueError by themselves for text they cannot convert, but with a message about "
    "Python, not about orders: catch it and raise your own, quoting what was typed.",
)
def malformed(s):
    refusal(s, order("ALD", "hold", "10", "66.43"), HOLDINGS, CASH, quote="hold")
    refusal(s, order("ALD", "SELL", "lots", "66.43"), HOLDINGS, CASH, quote="lots")
    refusal(s, order("ALD", "SELL", "40.5", "66.43"), HOLDINGS, CASH, quote="40.5")
    refusal(s, order("ALD", "SELL", "0", "66.43"), HOLDINGS, CASH)
    refusal(s, order("ALD", "SELL", "-10", "66.43"), HOLDINGS, CASH, quote="-10")
    refusal(s, order("ALD", "SELL", "10", "n/a"), HOLDINGS, CASH, quote="n/a")
    refusal(s, order("ALD", "SELL", "10", "0"), HOLDINGS, CASH)
    refusal(s, order("ALD", "SELL", "10", "-3.5"), HOLDINGS, CASH, quote="-3.5")


@check(
    "check_order: sales are limited by the holding and purchases by the cash, and the limits themselves are allowed",
    category="edge",
    concept="py.validation",
    feedback="The rules say a sale may not exceed the shares held and a purchase may not cost more than "
    "the cash. Selling exactly the whole holding, or spending exactly the whole balance, exceeds "
    "nothing. A ticker that is not in `holdings` is a holding of zero, which is a rule to report, not a "
    "KeyError to stumble over.",
)
def limits(s):
    refusal(s, order("ALD", "SELL", "4000", "66.43"), HOLDINGS, CASH)
    passes(s, order("ALD", "SELL", "400", "66.43"), HOLDINGS, CASH)
    refusal(s, order("QLN", "SELL", "10", "114.59"), HOLDINGS, CASH)
    passes(s, order("GRB", "BUY", "160", "62.50"), HOLDINGS, CASH)
    refusal(s, order("GRB", "BUY", "161", "62.50"), HOLDINGS, CASH)


@check("run_orders: accepted orders, rejected lines, and the account they leave behind", concept="py.exceptions")
def whole_sheet(s):
    orders = [
        order("ALD", "SELL", "100", "66.00"),
        order("QLN", "BUY", "50", "114.00"),
        order("DNP", "SELL", "300", "134.00"),
        order("BWS", "BUY", "1o0", "10.50"),
        order("BWS", "BUY", "500", "10.50"),
        order("ALD", "BUY", "10", "66.00"),
    ]
    what = "run_orders(orders, holdings, 5000.0)"
    result = sheet(s.call("run_orders", orders, {"ALD": 400, "DNP": 250}, 5000.0), what)
    expect.equal(
        [(item["ticker"], item["side"], item["quantity"]) for item in result["accepted"]],
        [("ALD", "SELL", 100), ("QLN", "BUY", 50), ("BWS", "BUY", 500)],
        what=f"the accepted orders of {what}",
    )
    expect.equal([item[0] for item in result["rejected"]], [3, 4, 6], what=f"the rejected lines of {what}")
    expect_account(result, {"ALD": 300, "DNP": 250, "QLN": 50, "BWS": 500}, 650.0, what)


@check(
    "run_orders: each order is checked against the account as the earlier orders left it",
    concept="py.validation",
    feedback="The account moves as the sheet is worked through. Check every order against a working "
    "copy of the holdings and the current cash, and update both after each accepted order, so that a "
    "sale can pay for a later purchase and shares cannot be sold twice.",
)
def in_sequence(s):
    orders = [
        order("GRB", "BUY", "300", "10.00"),
        order("DNP", "SELL", "50", "134.00"),
        order("GRB", "BUY", "300", "10.00"),
        order("DNP", "SELL", "250", "134.00"),
        order("DNP", "SELL", "200", "134.00"),
    ]
    what = "run_orders(orders, holdings, 2000.0)"
    result = sheet(s.call("run_orders", orders, {"DNP": 250}, 2000.0), what)
    expect.equal([item[0] for item in result["rejected"]], [1, 4], what=f"the rejected lines of {what}")
    expect.equal(len(result["accepted"]), 3, what=f'len({what}["accepted"])')
    expect_account(result, {"DNP": 0, "GRB": 300}, 32_500.0, what)


@check(
    "run_orders leaves the holdings it was given untouched",
    category="quality",
    concept="py.validation",
    feedback="`holdings` is the caller's record of the account. Work on a copy (`dict(holdings)`) and "
    "return that; otherwise a sheet that is checked twice is checked against two different accounts.",
)
def account_untouched(s):
    orders = [order("ALD", "SELL", "100", "66.00"), order("QLN", "BUY", "20", "114.00")]
    holdings = {"ALD": 400, "DNP": 250}
    what = "run_orders(orders, holdings, 5000.0)"
    try:
        result = s.fn("run_orders")(orders, holdings, 5000.0)
    except Exception as error:  # noqa: BLE001 - reported to the player as a failed check
        raise CheckFailed(f"`{what}` raised {type(error).__name__}: {error}", raised=type(error).__name__) from None
    result = sheet(result, what)
    expect.equal(holdings, {"ALD": 400, "DNP": 250}, what=f"the `holdings` dict passed in, after {what}")
    expect.true(
        result["holdings"] is not holdings,
        'The "holdings" in the result is the very dict that was passed in. Return a new one.',
    )
    expect_account(result, {"ALD": 300, "DNP": 250, "QLN": 20}, 9320.0, what)


@check(
    "run_orders: negative opening cash raises ValueError before any order is checked",
    concept="py.validation",
    feedback="This is the difference between skip-and-record and stop. A fault in one order is recorded "
    "and the sheet continues. A fault in the account makes every check meaningless, so nothing should be "
    "checked at all: raise before the loop. An account with exactly zero cash is not at fault.",
)
def broken_account(s):
    orders = [order("ALD", "SELL", "100", "66.00")]
    expect.raises(ValueError, s.fn("run_orders"), orders, {"ALD": 400}, -250.0, what="run_orders(orders, holdings, -250.0)")
    what = "run_orders(orders, holdings, 0.0)"
    result = sheet(s.call("run_orders", orders, {"ALD": 400}, 0.0), what)
    expect.equal(len(result["accepted"]), 1, what=f'len({what}["accepted"])')
    expect_account(result, {"ALD": 300}, 6600.0, what)


@check(
    "run_orders treats only a broken rule as a rejection",
    category="quality",
    concept="py.exceptions",
    feedback="Naledi asked to see the error if the code falls over. A bare `except:` or `except "
    "Exception:` cannot tell a broken rule from a broken program: it lists both as rejected orders. "
    "Catch `ValueError`, which is what `check_order` raises for a rule, and nothing else.",
)
def only_value_error(s):
    orders = [order("ALD", "SELL", "100", "66.00")]
    expect.true(
        hides_a_bug(s, "check_order", "run_orders", orders, {"ALD": 400}, 5000.0) != "hidden",
        "I swapped `check_order` for a version with a bug in it (it raises a TypeError). `run_orders` "
        "listed the order as rejected and carried on, when it should have stopped with the TypeError.",
    )
    expect.true(
        not catches_everything(s, "run_orders"),
        "`run_orders` has a handler that catches every kind of exception. Name the one you expect: "
        "`except ValueError as error:`.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.validation",
    feedback="A hidden case interleaves accepted and rejected orders for the same share, sells a holding "
    "out completely and then tries to sell more, and runs a sheet with no orders on it. Each order is "
    "checked against the account as it stands at that line: after every accepted order above it, and "
    "untouched by every rejected one. An empty sheet is not an error and changes nothing.",
)
def rejected_changes_nothing(s):
    orders = [
        order("ALD", "BUY", "100", "66.00"),
        order("ALD", "SELL", "400", "66.00"),
        order("ALD", "SELL", "1", "66.00"),
        order("ALD", "BUY", "100", "66.00"),
        order("ALD", "BUY", "315", "66.00"),
        order("ALD", "BUY", "1", "66.00"),
    ]
    result = sheet(s.call("run_orders", orders, {"ALD": 400}, 1000.0), "run_orders(...)")
    expect.equal([item[0] for item in result["rejected"]], [1, 3, 6], what="the rejected lines")
    expect_account(result, {"ALD": 415}, 10.0, "the result")
    result = sheet(s.call("run_orders", [], {"DNP": 250}, 1234.5), "run_orders(...)")
    expect.equal(result["accepted"], [], what="the accepted orders of an empty sheet")
    expect.equal(result["rejected"], [], what="the rejected lines of an empty sheet")
    expect_account(result, {"DNP": 250}, 1234.5, "the result")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.exceptions",
    feedback="A hidden case types the sheet the way Dev does on a bad morning: mixed capitals and stray "
    "spaces in the side and the ticker, quantities that are blank, fractional or negative, prices that "
    "are blank, words or zero. Clean first, then judge: capitals and spaces are never a reason to "
    "reject, a share bought for the first time appears in the holdings under its clean ticker, and each "
    "rejected line carries exactly the message `check_order` raised for it.",
)
def a_bad_morning(s):
    holdings = {"DNP": 250, "KSC": 40}
    orders = [
        order(" dnp", " Sell ", " 50 ", " 134.00 "),
        order("fnm ", "bUy", "100", "28.50"),
        order("KSC", "SELL", "", "164.90"),
        order("KSC", "SELL", "12.5", "164.90"),
        order("KSC", "SELL", "-5", "164.90"),
        order("KSC", "SELL", "5", ""),
        order("KSC", "SELL", "5", "market"),
        order("KSC", "SELL", "5", "0.0"),
        order("KSC", "short", "5", "164.90"),
    ]
    result = sheet(s.call("run_orders", orders, holdings, 0.0), "run_orders(...)")
    expect.equal(
        [(item["ticker"], item["side"], item["quantity"]) for item in result["accepted"]],
        [("DNP", "SELL", 50), ("FNM", "BUY", 100)],
        what="the accepted orders",
    )
    expect.equal([item[0] for item in result["rejected"]], [3, 4, 5, 6, 7, 8, 9], what="the rejected lines")
    expect_account(result, {"DNP": 200, "KSC": 40, "FNM": 100}, 3850.0, "the result")
    for line, reason in result["rejected"]:
        expected = refusal(s, orders[line - 1], {"DNP": 200, "KSC": 40, "FNM": 100}, 3850.0)
        expect.equal(reason, expected, what=f"the reason recorded for line {line}")
