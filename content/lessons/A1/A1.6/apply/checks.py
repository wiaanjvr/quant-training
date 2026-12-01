import ast

from qcheck import check, expect, short

FEED = [
    {"ticker": "ALD", "currency": "USD", "price": "66.43", "eps": "3.70"},
    {"ticker": "GRB", "currency": "GBP", "price": "abc", "eps": "1.04"},
    {"ticker": " bws ", "currency": "gbp", "price": "10.59", "eps": "0.32"},
    {"ticker": "HLD", "currency": "EUR", "price": "46.14", "eps": "-1.92"},
    {"ticker": "OKG", "currency": "USD", "price": "0.00", "eps": "3.37"},
    {"ticker": "IRA", "currency": "USD", "price": "92.33"},
    {"ticker": "DNP", "currency": "ZAR", "price": "134.35", "eps": "7.27"},
]

TWO_CONTRACTS = (
    "`None` and an exception are different contracts. `None` travels with a record and says that a figure "
    "is not meaningful for a real company. An exception stops a record whose data cannot be true. "
    "Negative earnings belong to the first kind; a price of zero belongs to the second."
)


def refusal(s, name, *args):
    """Call a function that should refuse its input and return the message of the ValueError it raised."""
    return str(expect.raises(ValueError, s.fn(name), *args))


def names_field(message, field, call):
    expect.true(
        field in message.lower(),
        f"`{call}` raised ValueError with the message {message!r}. The message should name the field at "
        f"fault, `{field}`.",
    )


def split(result, what):
    """Check the shape of what load_feed gave back and unpack it."""
    expect.true(
        isinstance(result, (tuple, list)) and len(result) == 2,
        f"`{what}` should return two things, `(accepted, rejected)`, but it returned {short(result)}.",
    )
    accepted, rejected = result
    expect.is_type(accepted, list, what=f"the first item returned by {what}")
    expect.is_type(rejected, list, what=f"the second item returned by {what}")
    for item in accepted:
        expect.true(
            isinstance(item, dict) and "ticker" in item,
            f"`accepted` should contain the clean records, but one of its items is {short(item)}.",
        )
    for item in rejected:
        expect.true(
            isinstance(item, (tuple, list)) and len(item) == 2 and isinstance(item[1], str),
            f"Each entry of `rejected` should be a `(row_number, reason)` tuple with the reason as text, "
            f"but one of them is {short(item)}.",
        )
    return accepted, rejected


def hides_a_bug(s, helper, caller, *args):
    """Swap `helper` for a version with a bug in it and call `caller`.

    Returns "stopped" if the bug surfaced, "hidden" if the caller carried on, "not called" if it never used the helper.
    """
    s.fn(helper)
    calls = []

    def broken(*_args, **_kwargs):
        calls.append(1)
        raise TypeError("'NoneType' object is not subscriptable")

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


@check("clean_record: text is cleaned, numbers are floats, and the P/E is computed", concept="py.validation")
def cleans(s):
    raw = {"ticker": " bws ", "currency": "gbp", "price": "10.59", "eps": "0.32"}
    what = "clean_record(raw)"
    record = s.call("clean_record", raw)
    expect.is_type(record, dict, what=what)
    expect.equal(sorted(record), ["currency", "eps", "pe", "price", "ticker"], what=f"sorted({what})")
    expect.equal(record["ticker"], "BWS", what=f'{what}["ticker"]')
    expect.equal(record["currency"], "GBP", what=f'{what}["currency"]')
    for field, value in [("price", 10.59), ("eps", 0.32), ("pe", 33.09375)]:
        expect.is_type(record[field], float, what=f'{what}["{field}"]')
        expect.close(record[field], value, tol=1e-9, what=f'{what}["{field}"]')


@check(
    "clean_record: a loss-making company is accepted, with a P/E of None",
    category="edge",
    concept="py.validation",
    feedback=TWO_CONTRACTS,
)
def loss_maker(s):
    raw = {"ticker": "HLD", "currency": "EUR", "price": "46.14", "eps": "-1.92"}
    record = s.call("clean_record", raw)
    expect.is_type(record, dict, what="clean_record(raw)")
    expect.close(record.get("eps"), -1.92, what='clean_record(raw)["eps"]')
    expect.true(
        "pe" in record and record["pe"] is None,
        f"With EPS of -1.92 the P/E is not meaningful: `clean_record(raw)[\"pe\"]` should be None, "
        f"but it is {short(record.get('pe'))}.",
    )


@check(
    "clean_record: a missing field raises ValueError, not KeyError, and names the field",
    concept="py.exceptions",
    feedback="A field that is missing is not a field that is empty, and supplying a default for it "
    "invents data. Left alone, `raw[\"price\"]` on a record with no price raises KeyError, whose whole "
    "message is `'price'`. Test for the key first, or catch the KeyError, and raise a ValueError that "
    "says a field is missing and which one.",
)
def missing_field(s):
    message = refusal(s, "clean_record", {"ticker": "IRA", "currency": "USD", "price": "92.33"})
    names_field(message, "eps", 'clean_record({"ticker": "IRA", "currency": "USD", "price": "92.33"})')
    message = refusal(s, "clean_record", {"ticker": "IRA", "price": "92.33", "eps": "8.34"})
    names_field(message, "currency", 'clean_record({"ticker": "IRA", "price": "92.33", "eps": "8.34"})')


@check(
    "clean_record: a price or EPS that is not a number raises ValueError naming the field and the text",
    concept="py.exceptions",
    feedback="`float()` raises ValueError by itself, but its message does not say which field held the "
    "bad text. Catch it and raise your own.",
)
def not_a_number(s):
    for field, text in [("price", "n/a"), ("eps", "pending")]:
        raw = {"ticker": "GRB", "currency": "GBP", "price": "10.80", "eps": "1.04"}
        raw[field] = text
        call = f'clean_record with "{field}": "{text}"'
        message = refusal(s, "clean_record", raw)
        names_field(message, field, call)
        expect.true(
            text in message,
            f"`{call}` raised ValueError with the message {message!r}. The message should also quote "
            f"the text that arrived, {text!r}.",
        )


@check(
    "clean_record: a price of zero or below raises ValueError",
    concept="py.validation",
    feedback="Nothing fails on its own here: 0.00 divided by a positive EPS is a P/E of 0.0, and the "
    "company becomes the cheapest in the universe. " + TWO_CONTRACTS,
)
def impossible_price(s):
    for text in ["0.00", "-164.90"]:
        raw = {"ticker": "OKG", "currency": "USD", "price": text, "eps": "3.37"}
        message = refusal(s, "clean_record", raw)
        names_field(message, "price", f'clean_record with "price": "{text}"')


@check(
    "clean_record: the currency is cleaned first and then must be one of the four",
    concept="py.validation",
    feedback="Normalise, then validate: strip and upper-case the text before testing it, so that "
    "` zar ` is accepted and only a currency the firm does not hold is refused.",
)
def currency_rule(s):
    raw = {"ticker": "KSC", "currency": "AUD", "price": "164.90", "eps": "23.45"}
    names_field(refusal(s, "clean_record", raw), "currency", 'clean_record with "currency": "AUD"')
    raw = {"ticker": "DNP", "currency": " zar ", "price": "134.35", "eps": "7.27"}
    record = s.call("clean_record", raw)
    expect.is_type(record, dict, what='clean_record with "currency": " zar "')
    expect.equal(record.get("currency"), "ZAR", what='the cleaned currency for " zar "')


@check(
    "clean_record returns a new dict and leaves the raw record alone",
    category="quality",
    concept="py.validation",
)
def raw_untouched(s):
    raw = {"ticker": " bws ", "currency": "gbp", "price": "10.59", "eps": "0.32"}
    record = s.expect_no_mutation("clean_record", raw)
    expect.is_type(record, dict, what="clean_record(raw)")
    expect.true(record is not raw, "`clean_record` returned the very dict it was given. Build a new one.")


@check("load_feed: every record is accepted or rejected with its row number and reason", concept="py.exceptions")
def accounted_for(s):
    what = "load_feed(feed)"
    accepted, rejected = split(s.call("load_feed", FEED), what)
    expect.equal([record["ticker"] for record in accepted], ["ALD", "BWS", "HLD", "DNP"], what=f"the tickers accepted by {what}")
    expect.equal([item[0] for item in rejected], [2, 5, 6], what=f"the row numbers rejected by {what}")
    expect.equal(len(accepted) + len(rejected), len(FEED), what="len(accepted) + len(rejected)")
    for row_number, reason in rejected:
        expected = refusal(s, "clean_record", FEED[row_number - 1])
        expect.equal(reason, expected, what=f"the reason recorded for row {row_number}")


@check(
    "load_feed treats only ValueError as a rejection",
    category="quality",
    concept="py.exceptions",
    feedback="A rejection is a judgement about the data. A TypeError or a NameError is a fault in the "
    "code, and a handler that catches those as well files a bug under 'bad row', where it will be "
    "rejected quietly every morning. Catch `ValueError` and let everything else stop the load.",
)
def only_value_error(s):
    outcome = hides_a_bug(s, "clean_record", "load_feed", FEED[:2])
    expect.true(
        outcome != "not called",
        "`load_feed` never called `clean_record`. The brief asks it to call `clean_record` for every record.",
    )
    expect.true(
        outcome != "hidden",
        "I swapped `clean_record` for a version with a bug in it (it raises a TypeError). `load_feed` "
        "listed the rows as rejected and carried on, when the load should have stopped with the TypeError.",
    )
    expect.true(
        not catches_everything(s, "load_feed"),
        "`load_feed` has a handler that catches every kind of exception. Name the one you expect: "
        "`except ValueError as error:`.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.validation",
    feedback="A hidden case loads an empty feed, a feed in which every record is refused, a company that "
    "exactly broke even, and numbers with spaces around them. An empty feed gives two empty lists. "
    "Earnings of zero are not positive, so the P/E is None and the record is still accepted. Row numbers "
    "count every record, accepted or not, and the records passed in are left as they were.",
)
def awkward_feeds(s):
    accepted, rejected = split(s.call("load_feed", []), "load_feed(...)")
    expect.equal(accepted, [], what="the accepted records of an empty feed")
    expect.equal(rejected, [], what="the rejected rows of an empty feed")
    bad = [
        {"ticker": "FNM", "currency": "EUR", "price": "-28.62", "eps": "2.01"},
        {"ticker": "LKD", "currency": "usd", "eps": "4.44"},
        {"ticker": "ELB", "currency": "JPY", "price": "55.74", "eps": "-1.67"},
    ]
    accepted, rejected = split(s.call("load_feed", bad), "load_feed(...)")
    expect.equal(accepted, [], what="the accepted records")
    expect.equal([item[0] for item in rejected], [1, 2, 3], what="the rejected row numbers")
    mixed = [
        {"ticker": "elb", "currency": " usd", "price": " 55.74 ", "eps": "0.00"},
        {"ticker": "QLN", "currency": "USD", "price": "", "eps": "3.81"},
        {"ticker": "KSC ", "currency": "USD", "price": "164.90", "eps": " 23.45"},
    ]
    result = s.expect_no_mutation("load_feed", mixed)
    accepted, rejected = split(result, "load_feed(...)")
    expect.equal([record["ticker"] for record in accepted], ["ELB", "KSC"], what="the accepted tickers")
    expect.true(accepted[0].get("pe") is None, "A company with earnings of exactly zero has no meaningful P/E.")
    expect.close(accepted[0].get("price"), 55.74, what="a cleaned price")
    expect.close(accepted[1].get("pe"), 164.90 / 23.45, tol=1e-9, what="a P/E")
    expect.equal([item[0] for item in rejected], [2], what="the rejected row numbers")
