import ast

from qcheck import check, expect, short

FEED = [
    ("ALD", "64.10", "66.43"),
    ("OKG", "0.00", "56.36"),
    ("BWS", "10.80", "10.59"),
    ("HLD", "n/a", "46.14"),
    ("DNP", "131.00", "134.35"),
]

NOT_PYTHONS_RULE = (
    "Python raises only when it cannot compute. Dividing by a negative price works, and dividing by zero "
    "fails with a message about division, not about prices. The rule that a price must be positive is "
    "yours: test for it before the calculation and `raise ValueError(...)` yourself."
)


def refusal(s, name, *args):
    """Call a function that should refuse its input and return the message of the ValueError it raised."""
    return str(expect.raises(ValueError, s.fn(name), *args))


def split(result, what):
    """Check the shape of what weekly_returns gave back and unpack it."""
    expect.true(
        isinstance(result, (tuple, list)) and len(result) == 2,
        f"`{what}` should return two things, `(returns, rejected)`, but it returned {short(result)}.",
    )
    returns, rejected = result
    expect.is_type(returns, dict, what=f"the first item returned by {what}")
    expect.is_type(rejected, list, what=f"the second item returned by {what}")
    for item in rejected:
        expect.true(
            isinstance(item, (tuple, list)) and len(item) == 2 and isinstance(item[1], str),
            f"Each entry of `rejected` should be a `(ticker, reason)` tuple with the reason as text, "
            f"but one of them is {short(item)}.",
        )
    return returns, rejected


def hides_a_bug(s, helper, caller, *args):
    """Swap `helper` for a version with a bug in it and call `caller`.

    Returns "stopped" if the bug surfaced, "hidden" if the caller carried on, "not called" if it never used the helper.
    """
    s.fn(helper)
    calls = []

    def broken(*_args, **_kwargs):
        calls.append(1)
        raise TypeError("unsupported operand type(s) for /: 'str' and 'float'")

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


@check("checked_return: an ordinary rise and an ordinary fall", concept="fin.simple_return")
def ordinary(s):
    s.expect_call("checked_return", 100.0, 110.0, returns=0.10)
    s.expect_call("checked_return", 80.0, 60.0, returns=-0.25)


@check("checked_return: a start price of zero raises ValueError", concept="py.validation", feedback=NOT_PYTHONS_RULE)
def zero_start(s):
    refusal(s, "checked_return", 0.0, 12.5)


@check(
    "checked_return: negative prices are refused, a worthless share is not",
    category="edge",
    concept="py.validation",
    feedback="A rule should refuse what is impossible and nothing else. A negative price cannot happen, "
    "and Python will divide by one without complaint, so the guard has to be yours. An end price of "
    "exactly zero can happen: the share became worthless, and the honest answer is a return of -1.0.",
)
def impossible_prices(s):
    refusal(s, "checked_return", -100.0, 110.0)
    refusal(s, "checked_return", 50.0, -1.0)
    s.expect_call("checked_return", 12.5, 0.0, returns=-1.0)


@check(
    "checked_return: the message shows the value that was refused",
    category="quality",
    concept="py.validation",
    feedback="A message is read by whoever has to repair the data. `price must be positive` sends them "
    "looking; `start price must be positive, got -4.25` tells them what to look for. Put the value into "
    "the message with an f-string.",
)
def message_has_value(s):
    message = refusal(s, "checked_return", -4.25, 10.0)
    expect.true(
        "-4.25" in message,
        f"`checked_return(-4.25, 10.0)` raised ValueError with the message {message!r}. "
        "The message should include the value it refused, -4.25.",
    )
    message = refusal(s, "checked_return", 10.0, -0.75)
    expect.true(
        "-0.75" in message,
        f"`checked_return(10.0, -0.75)` raised ValueError with the message {message!r}. "
        "The message should include the value it refused, -0.75.",
    )


@check("parse_price: spaces and thousands separators are removed before converting", concept="py.exceptions")
def parse_clean(s):
    s.expect_call("parse_price", " 66.43 ", returns=66.43)
    s.expect_call("parse_price", "1,250.50", returns=1250.5)
    s.expect_call("parse_price", " 2,104,000 ", returns=2104000.0)


@check(
    "parse_price: text that is not a number raises a ValueError that says so in the firm's terms",
    concept="py.exceptions",
    feedback="`float()` already raises ValueError, but its message describes float's difficulty, not the "
    "feed's. Catch it and raise your own, saying that a price was expected and quoting the text you "
    "were given.",
)
def parse_refuses(s):
    for text in ["n/a", "12.5p", ""]:
        message = refusal(s, "parse_price", text)
        expect.true(
            "price" in message.lower() and text in message,
            f"`parse_price({text!r})` raised ValueError with the message {message!r}. "
            f"The message should contain the word `price` and the text it was given, {text!r}.",
        )


@check("weekly_returns: good rows are computed, bad rows are recorded with their reason", concept="py.exceptions")
def computed_and_recorded(s):
    what = "weekly_returns(feed)"
    returns, rejected = split(s.call("weekly_returns", FEED), what)
    expect.equal(sorted(returns), ["ALD", "BWS", "DNP"], what=f"the tickers in the returns from {what}")
    expect.close(returns["ALD"], (66.43 - 64.10) / 64.10, tol=1e-12, what='returns["ALD"]')
    expect.close(returns["BWS"], (10.59 - 10.80) / 10.80, tol=1e-12, what='returns["BWS"]')
    expect.equal([item[0] for item in rejected], ["OKG", "HLD"], what=f"the tickers rejected by {what}")
    reasons = dict(rejected)
    expect.equal(reasons["OKG"], refusal(s, "checked_return", 0.0, 56.36), what="the reason recorded for OKG")
    expect.equal(reasons["HLD"], refusal(s, "parse_price", "n/a"), what="the reason recorded for HLD")


@check(
    "weekly_returns: a bad row costs one row, not the rest of the feed",
    concept="py.exceptions",
    feedback="If the rows after a bad one are missing, the `try` is around the loop instead of inside "
    "it: the first exception leaves the loop for good. Put the `try` and `except` inside the `for`.",
)
def survives_a_bad_row(s):
    feed = [("OKG", "0.00", "56.36"), ("ALD", "64.10", "66.43"), ("HLD", "46.14", "n/a"), ("QLN", "110.00", "114.59")]
    returns, rejected = split(s.call("weekly_returns", feed), "weekly_returns(feed)")
    expect.equal(sorted(returns), ["ALD", "QLN"], what="the tickers computed after the first bad row")
    expect.equal(len(returns) + len(rejected), 4, what="len(returns) + len(rejected) for a feed of four rows")


@check(
    "weekly_returns catches ValueError and nothing else",
    category="quality",
    concept="py.exceptions",
    feedback="A handler should catch the failure you foresaw: bad data, which your functions report as "
    "ValueError. A bare `except:` or `except Exception:` also catches the failures you did not foresee, "
    "a misspelt name or a wrong type, and turns a bug in the code into a quietly rejected row.",
)
def only_value_error(s):
    outcome = hides_a_bug(s, "parse_price", "weekly_returns", [("ALD", "64.10", "66.43")])
    expect.true(
        outcome != "not called",
        "`weekly_returns` never called `parse_price`. The brief asks it to parse both prices with "
        "`parse_price` and to compute the return with `checked_return`.",
    )
    expect.true(
        outcome != "hidden",
        "I swapped `parse_price` for a version with a bug in it (it raises a TypeError). `weekly_returns` "
        "carried on as though the data were at fault, when the run should have stopped with the TypeError.",
    )
    expect.true(
        not catches_everything(s, "weekly_returns"),
        "`weekly_returns` has a handler that catches every kind of exception. Name the one you expect: "
        "`except ValueError as error:`.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.validation",
    feedback="A hidden case uses a feed with nothing in it, a feed in which every row is bad, a row whose "
    "second price is the unusable one, and prices that arrive as negative text. Every row must end up "
    "either in `returns` or in `rejected`, whichever of its two prices is at fault, and an empty feed is "
    "not an error.",
)
def awkward_feeds(s):
    returns, rejected = split(s.call("weekly_returns", []), "weekly_returns(...)")
    expect.equal(returns, {}, what="the returns from an empty feed")
    expect.equal(rejected, [], what="the rejects from an empty feed")
    feed = [("GRB", "10.80", ""), ("FNM", "-28.62", "28.62"), ("LKD", "76.10", "-1.00"), ("ELB", "n/a", "n/a")]
    returns, rejected = split(s.call("weekly_returns", feed), "weekly_returns(...)")
    expect.equal(returns, {}, what="the returns")
    expect.equal([item[0] for item in rejected], ["GRB", "FNM", "LKD", "ELB"], what="the rejected tickers")
    feed = [("KSC", " 1,649.00 ", "1,731.45"), ("VRC", "73.90", "0")]
    returns, rejected = split(s.call("weekly_returns", feed), "weekly_returns(...)")
    expect.close(returns.get("KSC"), 0.05, tol=1e-9, what="a return")
    expect.close(returns.get("VRC"), -1.0, tol=1e-9, what="a return")
    expect.equal(rejected, [], what="the rejects")
