import ast
import json
import os
import time

from qcheck import CheckFailed, check, expect, short

RATES = {"GBP": 1.27, "EUR": 1.08, "ZAR": 0.055}  # US dollars per one unit of each currency

TRANSPARENT = (
    "A decorator replaces a function with a wrapper. For callers to notice nothing, the wrapper must "
    "pass on every positional and keyword argument, hand back the result, let exceptions through, and "
    "keep the function's name and docstring, which is what `functools.wraps` is for."
)
TRAIL = (
    "`audit_trail(path)` is a context manager: entering it makes the trail the place audited calls are "
    "written to, and leaving it, by any route, retires the trail and closes the file. While it is open, "
    "each audited call adds one line of JSON with exactly the keys `function`, `status`, `error` and "
    "`seconds`."
)
LAYOUT = (
    "Compare your line with the specification character by character. The label is left-aligned in 10 "
    "characters, the value right-aligned in 16 with thousands separators and two decimals, and the weight "
    "right-aligned in 9 as a percentage with one decimal. The asset classes are in alphabetical order and "
    "the `total` line comes last."
)


# ---- helpers ------------------------------------------------------------------------------


def lookup(s, name):
    if not s.has(name):
        raise CheckFailed(
            f"I could not find `{name}`. The specification names it exactly, and it must be defined at "
            "the top level of your file."
        )
    return s.ns[name]


def build(s, class_name, /, **fields):
    """Construct one of the player's classes, turning any failure into a readable message."""
    target = lookup(s, class_name)
    try:
        return target(**fields)
    except Exception as exc:
        text = ", ".join(f"{key}={short(value)}" for key, value in fields.items())
        raise CheckFailed(
            f"`{class_name}({text})` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None


def equity(s, identifier, currency, price, quantity):
    share = build(s, "Equity", identifier=identifier, currency=currency, price=price)
    return build(s, "Position", instrument=share, quantity=quantity)


def cash(s, currency, balance):
    return build(s, "Position", instrument=build(s, "Cash", currency=currency), quantity=balance)


def okafor(s):
    """The seven positions of okafor_positions.jsonl. In US dollars at RATES they are worth 2,833,371.50."""
    sterling_bond = build(
        s, "Bond", identifier="ALD-4.25-2031", currency="GBP", clean_price=98.75, coupon_rate=0.0425, days_accrued=73
    )
    rand_bond = build(
        s, "Bond", identifier="DVR-8.875-2035", currency="ZAR", clean_price=91.20, coupon_rate=0.08875, days_accrued=146
    )
    fund = build(
        s, "Fund", identifier="VHGEF", currency="USD", units_in_issue=100_000,
        holdings=[equity(s, "JNF", "USD", 132.57, 10_000), cash(s, "USD", 250_000.0)],
    )
    positions = [
        equity(s, "ALD", "USD", 66.43, 12_000),
        equity(s, "BWS", "GBP", 10.59, 45_000),
        build(s, "Position", instrument=sterling_bond, quantity=400_000),
        build(s, "Position", instrument=rand_bond, quantity=6_000_000),
        cash(s, "USD", 185_000.0),
        cash(s, "EUR", -42_000.0),
        build(s, "Position", instrument=fund, quantity=30_000),
    ]
    return build(s, "Portfolio", name="Okafor Family Trust", base_currency="USD", positions=positions)


OKAFOR_STATEMENT = [
    "Okafor Family Trust: valuation in USD",
    "bond            818,643.00    28.9%",
    "cash            139,640.00     4.9%",
    "equity        1,402,378.50    49.5%",
    "fund            472,710.00    16.7%",
    "total         2,833,371.50   100.0%",
]


def audit(s, function):
    """Apply the player's decorator to a function defined by the check."""
    decorator = s.fn("audited")
    try:
        wrapped = decorator(function)
    except Exception as exc:
        raise CheckFailed(
            f"Applying `@audited` to a function raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None
    expect.true(
        callable(wrapped),
        f"`audited(function)` should return a function to call in its place, but it returned {short(wrapped)}.",
    )
    return wrapped


def growth(start, end=110.0):
    """Simple return between two values, as a decimal."""
    return end / start - 1


def convert(amount, currency):
    """Convert an amount to US dollars, or raise KeyError when there is no rate."""
    return amount * RATES[currency]


def fresh(name):
    """A path in the workspace that does not exist yet."""
    if os.path.exists(name):
        os.remove(name)
    return name


def entries(path):
    """The audit entries in a file: one dict per line."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as handle:
        lines = [line for line in handle.read().splitlines() if line.strip()]
    found = []
    for number, line in enumerate(lines, start=1):
        try:
            entry = json.loads(line)
        except ValueError:
            raise CheckFailed(f"Line {number} of the audit file is not JSON: {short(line)}") from None
        expect.true(isinstance(entry, dict), f"Line {number} of the audit file should be a JSON object: {short(line)}")
        found.append(entry)
    return found


def open_trail(s, path):
    manager = s.fn("audit_trail")
    try:
        return manager(path)
    except Exception as exc:
        raise CheckFailed(
            f"`audit_trail({path!r})` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None


def statement_lines(s, portfolio, rates, **keywords):
    function = s.fn("statement")
    extra = "".join(f", {key}={value!r}" for key, value in keywords.items())
    try:
        text = function(portfolio, rates, **keywords)
    except Exception as exc:
        raise CheckFailed(
            f"`statement(portfolio, rates{extra})` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None
    if text is None:
        raise CheckFailed("`statement` returned None. It must return the statement as one string.")
    expect.is_type(text, str, what="statement(portfolio, rates)")
    return [line.rstrip() for line in text.rstrip("\n").split("\n")]


def compare(lines, expected):
    for index, wanted in enumerate(expected):
        if index >= len(lines):
            raise CheckFailed(f"The statement has {len(lines)} lines but line {index + 1} was expected:\n  {wanted!r}")
        if lines[index] != wanted:
            raise CheckFailed(
                f"Line {index + 1} of the statement should be\n  {wanted!r}\nbut yours is\n  {lines[index]!r}"
            )
    expect.equal(len(lines), len(expected), what="the number of lines in the statement")


def untyped(source):
    """Public functions and methods whose signature is missing a type hint."""
    problems = []

    def visit(body, prefix):
        for node in body:
            if isinstance(node, ast.ClassDef):
                visit(node.body, f"{prefix}{node.name}.")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("_") and node.name != "__init__":
                    continue
                arguments = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
                arguments += [extra for extra in (node.args.vararg, node.args.kwarg) if extra is not None]
                bare = [a.arg for a in arguments if a.annotation is None and a.arg not in ("self", "cls")]
                if bare:
                    problems.append(f"`{prefix}{node.name}` (parameter {', '.join(bare)})")
                if node.returns is None and node.name != "__init__":
                    problems.append(f"`{prefix}{node.name}` (return type)")

    visit(ast.parse(source).body, "")
    return problems


# ---- visible checks ---------------------------------------------------------------------------


@check("An audited function behaves exactly as it did before", concept="py.decorators", feedback=TRANSPARENT)
def audited_is_transparent(s):
    wrapped = audit(s, growth)
    try:
        results = [wrapped(100.0), wrapped(100.0, 125.0), wrapped(start=80.0, end=100.0)]
    except Exception as exc:
        raise CheckFailed(
            f"Calling an audited function raised {type(exc).__name__}: {exc}. It was called with one "
            "positional argument, with two, and with keyword arguments."
        ) from None
    expect.true(
        results[0] is not None, "An audited function returned None. The wrapper must hand back the function's result."
    )
    expect.seq_close(results, [0.10, 0.25, 0.25], tol=1e-12, what="results of the audited function")
    expect.equal(wrapped.__name__, "growth", what="the audited function's __name__")
    expect.equal(wrapped.__doc__, growth.__doc__, what="the audited function's __doc__")


@check("Inside a trail, every audited call is one line of JSON", concept="py.context_managers", feedback=TRAIL)
def trail_records_calls(s):
    wrapped_growth, wrapped_convert = audit(s, growth), audit(s, convert)
    path = fresh("check_trail_records.jsonl")
    with open_trail(s, path):
        wrapped_growth(100.0, 110.0)
        wrapped_convert(1_000.0, "GBP")
        wrapped_growth(start=50.0)
    found = entries(path)
    expect.equal(len(found), 3, what="the number of lines in the audit file after three audited calls")
    expect.equal([entry.get("function") for entry in found], ["growth", "convert", "growth"], what="the functions recorded")
    for entry in found:
        expect.equal(sorted(entry), ["error", "function", "seconds", "status"], what="the keys of an audit entry")
        expect.equal(entry["status"], "ok", what='entry["status"] for a call that returned')
        expect.true(entry["error"] is None, f'`entry["error"]` should be null for a call that returned, not {entry["error"]!r}.')
        expect.is_type(entry["seconds"], float, what='entry["seconds"]')
        expect.true(0 <= entry["seconds"] < 1, f'`entry["seconds"]` should be the time the call took, not {entry["seconds"]!r}.')


@check(
    "A call that raises is recorded, and the exception still reaches the caller",
    concept="py.decorators",
    feedback="An audit trail that only records successes hides exactly the calls somebody will ask about. "
    "Record the failure, with the name of the exception's class, and then let the same exception "
    "continue: the decorator observes, it does not handle.",
)
def errors_recorded(s):
    wrapped = audit(s, convert)
    path = fresh("check_trail_errors.jsonl")
    with open_trail(s, path):
        try:
            result = wrapped(1_000.0, "CHF")
        except KeyError:
            pass
        except Exception as exc:
            raise CheckFailed(
                f"The audited function raised KeyError, but its caller saw {type(exc).__name__}: {exc}. "
                "The original exception should pass through unchanged."
            ) from None
        else:
            raise CheckFailed(
                f"The audited function raised KeyError, but its caller received {short(result)}. "
                "The decorator must not swallow exceptions."
            )
        wrapped(1_000.0, "EUR")
    found = entries(path)
    expect.equal(len(found), 2, what="the number of lines in the audit file after a failing and a successful call")
    expect.equal(found[0].get("status"), "error", what='entry["status"] for a call that raised')
    expect.equal(found[0].get("error"), "KeyError", what='entry["error"] for a call that raised KeyError')
    expect.equal(found[1].get("status"), "ok", what='entry["status"] for the call after it')


@check(
    "With no trail open, audited functions run and record nothing",
    category="edge",
    concept="py.decorators",
    feedback="Most calls in the firm happen outside any audit run. An audited function must then behave "
    "as an ordinary function: no file, no error. " + TRAIL,
)
def silent_without_trail(s):
    wrapped = audit(s, growth)
    before = set(os.listdir("."))
    try:
        result = wrapped(100.0, 121.0)
    except Exception as exc:
        raise CheckFailed(
            f"With no audit trail open, an audited function raised {type(exc).__name__}: {exc}"
        ) from None
    expect.close(result, 0.21, tol=1e-12, what="an audited call made with no trail open")
    created = sorted(set(os.listdir(".")) - before)
    expect.true(not created, f"An audited call made with no trail open created {created}.")
    path = fresh("check_trail_closed.jsonl")
    with open_trail(s, path):
        wrapped(100.0, 105.0)
    wrapped(100.0, 108.0)
    expect.equal(len(entries(path)), 1, what="the number of lines in the audit file once the trail has closed")


@check(
    "statement shows value and weight by asset class, in base currency",
    concept="fin.portfolio_weights",
    feedback=LAYOUT,
)
def statement_layout(s):
    compare(statement_lines(s, okafor(s), RATES), OKAFOR_STATEMENT)


@check(
    "statement reports the change since the previous valuation, and is itself audited",
    concept="fin.simple_return",
    feedback="The change is a simple return on value: this valuation divided by the previous one, minus "
    "one. It is held as a decimal and shown as a signed percentage with two decimals. `statement` is one "
    "of the functions the firm audits, so a call inside a trail must leave an entry.",
)
def statement_change(s):
    path = fresh("check_trail_statement.jsonl")
    with open_trail(s, path):
        lines = statement_lines(s, okafor(s), RATES, previous_value=2_780_000.00)
    compare(lines, OKAFOR_STATEMENT + ["change since previous valuation: +1.92%"])
    recorded = [entry.get("function") for entry in entries(path)]
    expect.true(
        "statement" in recorded,
        f"`statement` was called inside an audit trail, but the functions recorded were {recorded}. "
        "Decorate it with `@audited`.",
    )


@check(
    "The public interface carries type hints",
    category="quality",
    concept="py.type_hints",
    feedback="Three desks will call this library without reading its source. Every public function, "
    "method and property should say what it accepts and what it returns. For a decorator, "
    "`Callable[..., Any]` says honestly that it takes any function and returns one.",
)
def typed_interface(s):
    for name in ("audit_trail", "audited", "statement"):
        s.fn(name)
    problems = untyped(s.source)
    expect.true(not problems, "These are missing type hints: " + "; ".join(problems[:6]) + ".")


@check(
    "A trail closes properly even when the run inside it fails",
    category="edge",
    concept="py.context_managers",
    feedback="The reason to use a context manager is the exit: it runs whether the block finishes or "
    "raises. A failed run must still leave a complete, closed file behind, must not hide the failure, "
    "and must not leave the trail open for whatever runs next. " + TRAIL,
)
def trail_survives_failure(s):
    wrapped = audit(s, growth)
    path = fresh("check_trail_failure.jsonl")
    try:
        with open_trail(s, path):
            wrapped(100.0, 103.0)
            raise RuntimeError("the month-end run stopped half way")
    except RuntimeError:
        pass
    else:
        raise CheckFailed(
            "A RuntimeError raised inside `with audit_trail(...)` never reached the caller. The context "
            "manager must not swallow the exception."
        )
    expect.equal(len(entries(path)), 1, what="the number of lines in the audit file after the failed run")
    try:
        wrapped(100.0, 104.0)
    except Exception as exc:
        raise CheckFailed(
            f"After the failed run, the next audited call raised {type(exc).__name__} ({str(exc).rstrip('.')}). "
            "The file was closed, but the trail was never retired, so audited calls are still trying to "
            "write to it."
        ) from None
    expect.equal(
        len(entries(path)), 1,
        what="the number of lines in the audit file after a later call (the trail should have been retired)",
    )


# ---- hidden checks ----------------------------------------------------------------------------


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.context_managers",
    feedback="Hidden cases treat the trail as a record that must survive a bad night. A second run on "
    "the same file must add to it, never replace it. An entry must be on disk as soon as the call "
    "returns, not when the file is eventually closed. When one trail is opened inside another, the "
    "inner one takes the entries until it closes, and then the outer one resumes. And `seconds` must be "
    "the time the call really took.",
)
def trail_is_durable(s):
    wrapped = audit(s, growth)
    path = fresh("check_trail_durable.jsonl")
    with open(path, "w", encoding="utf-8") as earlier:
        earlier.write('{"function": "earlier_run", "status": "ok", "error": null, "seconds": 0.5}\n')
    with open_trail(s, path):
        wrapped(100.0, 101.0)
        expect.equal(len(entries(path)), 2, what="lines on disk")
        wrapped(100.0, 102.0)
        expect.equal(len(entries(path)), 3, what="lines on disk")
    with open_trail(s, path):
        wrapped(100.0, 103.0)
    found = entries(path)
    expect.equal([entry.get("function") for entry in found], ["earlier_run", "growth", "growth", "growth"], what="functions")

    outer, inner = fresh("check_trail_outer.jsonl"), fresh("check_trail_inner.jsonl")
    with open_trail(s, outer):
        wrapped(100.0, 101.0)
        with open_trail(s, inner):
            wrapped(100.0, 102.0)
            wrapped(100.0, 103.0)
        wrapped(100.0, 104.0)
    expect.equal(len(entries(inner)), 2, what="inner entries")
    expect.equal(len(entries(outer)), 2, what="outer entries")

    def slow_valuation():
        """A stand-in for a valuation that takes a twentieth of a second."""
        time.sleep(0.05)
        return 1.0

    timed = fresh("check_trail_timed.jsonl")
    with open_trail(s, timed):
        audit(s, slow_valuation)()
    seconds = entries(timed)[0].get("seconds")
    expect.true(isinstance(seconds, float) and 0.04 <= seconds < 1.0, "seconds should be the elapsed time")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.simple_return",
    feedback="Hidden cases are statements for less tidy portfolios: one whose only asset class is cash, "
    "one where an overdraft makes an asset class negative, one that has fallen since the previous "
    "valuation, one in another base currency, and ones where a figure the statement divides by is zero "
    "or negative. A fall is a negative return with a minus sign; a previous value that is not positive, "
    "or a portfolio worth nothing, cannot be stated and is a ValueError.",
)
def statement_edges(s):
    only_cash = build(s, "Portfolio", name="Solberg Reserve", base_currency="GBP", positions=[cash(s, "GBP", 1_250_000.0)])
    compare(
        statement_lines(s, only_cash, {}, previous_value=1_300_000.0),
        [
            "Solberg Reserve: valuation in GBP",
            "cash          1,250,000.00   100.0%",
            "total         1,250,000.00   100.0%",
            "change since previous valuation: -3.85%",
        ],
    )
    geared = build(
        s, "Portfolio", name="Laurent Trust", base_currency="USD",
        positions=[equity(s, "NGB", "USD", 202.85, 10_000), cash(s, "EUR", -500_000.0)],
    )
    compare(
        statement_lines(s, geared, RATES, previous_value=1_488_500.0),
        [
            "Laurent Trust: valuation in USD",
            "cash           -540,000.00   -36.3%",
            "equity        2,028,500.00   136.3%",
            "total         1,488,500.00   100.0%",
            "change since previous valuation: +0.00%",
        ],
    )
    function = s.fn("statement")
    for label, arguments, keywords in [
        ("a previous value of zero", (only_cash, {}), {"previous_value": 0.0}),
        ("a negative previous value", (only_cash, {}), {"previous_value": -5.0}),
        ("a portfolio worth nothing", (build(s, "Portfolio", name="Empty", base_currency="USD"), RATES), {}),
    ]:
        try:
            function(*arguments, **keywords)
        except ValueError:
            continue
        except Exception as exc:
            raise CheckFailed(f"{label} should be a ValueError", raised=type(exc).__name__) from None
        raise CheckFailed(f"{label} should be a ValueError")
