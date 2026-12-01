import ast
import builtins

from qcheck import CheckFailed, check, expect

UNCHANGED = (
    "A refactoring changes how the code is written and nothing about what it does: the same accounts in, "
    "the same fees out, to the cent. Pin the behaviour of the original with tests before you touch it, "
    "and run them after every step."
)
NET = (
    "A characterisation test records what the code does today. It calls `quarterly_fees` (or "
    "`quarterly_fee`) with chosen accounts and asserts the exact result. A good net has a case for each "
    "service level, a case below a minimum, and a case that needs rounding: each is a separate way for a "
    "refactoring to go wrong."
)


# ---- structure helpers ----------------------------------------------------------------------

SHADOWABLE = {
    name
    for name in dir(builtins)
    if not name.startswith("_") and name.islower() and name not in {"copyright", "credits", "license", "exit", "quit"}
}
LOOP_NAMES = {"i", "j", "k", "n", "x", "y", "t", "w", "r", "p", "_"}


class _Review(ast.NodeVisitor):
    """The rules of Tobias's static review, so that a note from the review is also a failing check."""

    def __init__(self):
        self.notes, self.imported, self.used, self.short_ok = [], {}, set(), set()
        self.depth = 0  # how many functions enclose the node being visited

    def note(self, node, text):
        self.notes.append((getattr(node, "lineno", 0), text))

    def visit_Name(self, node):
        if not isinstance(node.ctx, ast.Store):
            self.used.add(node.id)
        elif node.id in SHADOWABLE:
            self.note(node, f"`{node.id}` hides the built-in of the same name")
        elif len(node.id) == 1 and node.id not in LOOP_NAMES and node.id not in self.short_ok:
            self.note(node, f"`{node.id}` is a one-letter name that does not say what it holds")

    def visit_For(self, node):
        self.short_ok |= {target.id for target in ast.walk(node.target) if isinstance(target, ast.Name)}
        self.generic_visit(node)

    visit_comprehension = visit_For

    def visit_Lambda(self, node):
        self.short_ok |= {argument.arg for argument in node.args.args}
        self.generic_visit(node)

    def visit_Import(self, node):
        for alias in node.names:
            self.imported[(alias.asname or alias.name).split(".")[0]] = node.lineno

    def visit_ImportFrom(self, node):
        if node.module == "__future__":
            return
        for alias in node.names:
            if alias.name == "*":
                self.note(node, f"`from {node.module} import *` hides where names come from")
            else:
                self.imported[alias.asname or alias.name] = node.lineno

    def visit_FunctionDef(self, node):
        defaults = [*node.args.defaults, *[d for d in node.args.kw_defaults if d is not None]]
        if any(isinstance(default, (ast.List, ast.Dict, ast.Set)) for default in defaults):
            self.note(node, f"`{node.name}` has a mutable default argument")
        for argument in [*node.args.args, *node.args.kwonlyargs]:
            if argument.arg in SHADOWABLE:
                self.note(node, f"parameter `{argument.arg}` of `{node.name}` hides the built-in of the same name")
        if self.depth == 0 and not ast.get_docstring(node) and not node.name.startswith("_"):
            self.note(node, f"`{node.name}` has no docstring")
        if (node.end_lineno or node.lineno) - node.lineno > 45:
            self.note(node, f"`{node.name}` is more than 45 lines long")
        self.depth += 1
        self.generic_visit(node)
        self.depth -= 1

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ExceptHandler(self, node):
        if node.type is None:
            self.note(node, "a bare `except:` catches every error")
        elif all(isinstance(statement, ast.Pass) for statement in node.body):
            self.note(node, "an `except` block discards the error without a trace")
        self.generic_visit(node)

    def visit_Compare(self, node):
        for operator, right in zip(node.ops, node.comparators):
            if isinstance(operator, (ast.Eq, ast.NotEq)) and isinstance(right, ast.Constant):
                if right.value is None:
                    self.note(node, "a comparison with None uses `==` or `!=` where `is` or `is not` is meant")
                elif right.value is True or right.value is False:
                    self.note(node, f"a comparison with {right.value} is redundant")
        self.generic_visit(node)


def review(source):
    """Review notes for the source, as 'line N: note' strings in line order."""
    reviewer = _Review()
    reviewer.visit(ast.parse(source))
    for name, line in reviewer.imported.items():
        if name not in reviewer.used:
            reviewer.notes.append((line, f"`{name}` is imported but never used"))
    return [f"line {line}: {text}" for line, text in sorted(set(reviewer.notes))]


def functions(s):
    """Every function defined in the player's source, as AST nodes."""
    return [node for node in ast.walk(s.tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]


def numbers_in(node):
    """Numeric literals written inside a piece of the syntax tree."""
    return [
        child.value
        for child in ast.walk(node)
        if isinstance(child, ast.Constant) and isinstance(child.value, (int, float)) and not isinstance(child.value, bool)
    ]


def if_depth(node, depth=0):
    """Deepest nesting of `if` statements under `node`. An `elif` continues its `if`; it does not nest."""
    deepest = depth
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.If):
            continues = isinstance(node, ast.If) and node.orelse == [child]
            deepest = max(deepest, if_depth(child, depth if continues else depth + 1))
        else:
            deepest = max(deepest, if_depth(child, depth))
    return deepest


def untyped(function):
    """What a function's signature is missing: parameter names without a hint, and 'return'."""
    arguments = [*function.args.posonlyargs, *function.args.args, *function.args.kwonlyargs]
    missing = [argument.arg for argument in arguments if argument.annotation is None]
    if function.returns is None:
        missing.append("the return type")
    return missing


def node_of(s, name):
    node = s.function_node(name)
    if node is None:
        raise CheckFailed(f"I could not find a function called `{name}` in your code.")
    return node


RATES = {"discretionary": (0.01, 250), "advisory": (0.0065, 250), "execution": (0.0025, 100)}


def original_fee(value, service):
    """What the original code charges one account. Unknown service levels raise KeyError."""
    rate, minimum = RATES[service]
    fee = value * rate / 4
    if fee < minimum:
        fee = minimum
    return round(fee, 2)


def original_fees(accounts):
    """What the original `fees` returns: accounts with an unknown service level are left out."""
    return {
        account["account"]: original_fee(account["value"], account["service"])
        for account in accounts
        if account["service"] in RATES
    }


def faulty(fee_function):
    """A pair of replacements for the player's two functions, built round one faulty fee calculation."""

    def fees(accounts):
        return {a["account"]: fee_function(a["value"], a["service"]) for a in accounts if a["service"] in RATES}

    return {"quarterly_fee": fee_function, "quarterly_fees": fees}


def no_minimum(value, service):
    return round(value * RATES[service][0] / 4, 2)


def one_rate_for_all(value, service):
    return round(max(value * 0.01 / 4, RATES[service][1]), 2)


def account(name, service, value):
    return {"account": name, "service": service, "value": value}


def expect_fees(actual, expected, what):
    expect.is_type(actual, dict, what=what)
    expect.equal(sorted(actual), sorted(expected), what=f"the accounts in {what}")
    for name, fee in expected.items():
        expect.close(actual[name], float(fee), tol=1e-6, what=f"{what}[{name!r}]")


def production_functions(s):
    """Top-level functions that are not tests."""
    return [node for node in s.tree.body if isinstance(node, ast.FunctionDef) and not node.name.startswith("test_")]


def failing_tests(s, replace=None):
    return [(name, message) for name, passed, message in s.run_tests(replace) if not passed]


BOOK = [
    account("OKA-001", "discretionary", 2_400_000.00),
    account("OKA-002", "execution", 310_000.00),
    account("HAR-001", "advisory", 1_234_567.89),
    account("LIN-004", "discretionary", 62_000.00),
]


# ---- behaviour ------------------------------------------------------------------------------


@check("quarterly_fees charges every account what fees charged it", concept="se.refactoring", feedback=UNCHANGED)
def same_fees(s):
    expect_fees(
        s.call("quarterly_fees", BOOK),
        {"OKA-001": 6000.00, "OKA-002": 193.75, "HAR-001": 2006.17, "LIN-004": 250.00},
        "quarterly_fees(accounts)",
    )
    expect_fees(s.call("quarterly_fees", []), {}, "quarterly_fees([])")


@check(
    "quarterly_fee handles each service level, its minimum and the rounding",
    category="edge",
    concept="se.refactoring",
    feedback="One function now does what three did, so it must reproduce all three: a quarter of the "
    "service level's annual rate, never less than that level's minimum, rounded to the cent. A fee "
    "exactly equal to the minimum is charged as it stands.",
)
def single_fee(s):
    s.expect_call("quarterly_fee", 2_400_000.00, "discretionary", returns=6000.00, tol=1e-6)
    s.expect_call("quarterly_fee", 2_400_000.00, "advisory", returns=3900.00, tol=1e-6)
    s.expect_call("quarterly_fee", 2_400_000.00, "execution", returns=1500.00, tol=1e-6)
    s.expect_call("quarterly_fee", 62_000.00, "advisory", returns=250.00, tol=1e-6)
    s.expect_call("quarterly_fee", 100_000.00, "discretionary", returns=250.00, tol=1e-6)
    s.expect_call("quarterly_fee", 100_000.00, "execution", returns=100.00, tol=1e-6)
    s.expect_call("quarterly_fee", 1_234_567.89, "advisory", returns=2006.17, tol=1e-6)


# ---- structure ------------------------------------------------------------------------------


@check(
    "Three copies have become one function with a name that says what it returns",
    category="quality",
    concept="se.clean_code",
    feedback="The three fee functions differ only in two numbers. Keep one function, `quarterly_fee(value, "
    "service)`, and let the numbers be data. Remove the copies: while they exist, the next person to add "
    "a service level will copy one of them again.",
)
def one_function(s):
    s.fn("quarterly_fee")
    s.fn("quarterly_fees")
    leftover = [name for name in ("fee_disc", "fee_adv", "fee_exec", "fees") if s.has(name)]
    expect.true(
        not leftover,
        f"{' and '.join(f'`{name}`' for name in leftover)} still exist{'' if len(leftover) > 1 else 's'} in the file.",
    )
    for name, parameters in [("quarterly_fee", ["value", "service"]), ("quarterly_fees", ["accounts"])]:
        found = [argument.arg for argument in node_of(s, name).args.args]
        expect.true(found == parameters, f"`{name}` should take the parameters {parameters}, but it takes {found}.")


@check(
    "The schedule is data: a new service level is one new entry",
    category="quality",
    concept="se.clean_code",
    feedback="`FEE_SCHEDULE` maps each service level to a pair: its annual rate and its minimum quarterly "
    "fee. Both functions should read everything they need about a service level from that table when "
    "they are called. Then adding a level is adding a line, with no new function and no new branch. No "
    "rate, minimum or number of quarters should be written inside a function.",
)
def schedule_is_data(s):
    schedule = s.var("FEE_SCHEDULE")
    expect.is_type(schedule, dict, what="FEE_SCHEDULE")
    expect.equal(sorted(schedule), sorted(RATES), what="the service levels in FEE_SCHEDULE")
    for service, (rate, minimum) in RATES.items():
        entry = schedule[service]
        expect.true(
            isinstance(entry, (tuple, list)) and len(entry) == 2,
            f"`FEE_SCHEDULE[{service!r}]` should be a pair (annual rate, minimum quarterly fee), not {entry!r}.",
        )
        expect.close(entry[0], rate, what=f"the annual rate in FEE_SCHEDULE[{service!r}]")
        expect.close(entry[1], float(minimum), what=f"the minimum fee in FEE_SCHEDULE[{service!r}]")
    expect.close(s.var("QUARTERS_PER_YEAR"), 4, what="QUARTERS_PER_YEAR")
    for function in production_functions(s):
        written = [number for number in numbers_in(function) if number in (0.01, 0.0065, 0.0025, 250, 100, 4)]
        expect.true(
            not written,
            f"`{function.name}` still contains the number {written[0] if written else ''}. It belongs in "
            "`FEE_SCHEDULE` or `QUARTERS_PER_YEAR`.",
        )
    schedule["family_office"] = (0.0045, 2500.0)
    try:
        s.expect_call("quarterly_fee", 4_000_000.00, "family_office", returns=4500.00, tol=1e-6)
        s.expect_call("quarterly_fee", 1_000_000.00, "family_office", returns=2500.00, tol=1e-6)
        expect_fees(
            s.call("quarterly_fees", [account("VAL-009", "family_office", 4_000_000.00), BOOK[1]]),
            {"VAL-009": 4500.00, "OKA-002": 193.75},
            "quarterly_fees(accounts) after adding a `family_office` entry to FEE_SCHEDULE",
        )
    finally:
        del schedule["family_office"]


@check(
    "Your safety net passes against the original and against your refactoring",
    concept="se.refactoring",
    feedback=NET,
)
def net_holds(s):
    tests = s.tests()
    expect.true(
        len(tests) >= 3,
        f"I found {len(tests)} test function{'s' if len(tests) != 1 else ''}. Write at least three, each "
        "named `test_...`, each pinning one thing the original does.",
    )
    for name, message in failing_tests(s, {"quarterly_fee": original_fee, "quarterly_fees": original_fees}):
        raise CheckFailed(
            f"`{name}` fails against the original behaviour ({message}). A characterisation test records "
            "what the code does today, whether or not you think it should."
        )
    for name, message in failing_tests(s):
        raise CheckFailed(
            f"`{name}` passes against the original but fails against your refactoring ({message}). "
            "The net has done its job: the behaviour changed."
        )


@check("Your safety net notices a version that forgets the minimum fee", concept="se.refactoring", feedback=NET)
def net_catches_minimum(s):
    expect.true(
        failing_tests(s, faulty(no_minimum)),
        "Every one of your tests passes against a version that never applies the minimum fee. Pin an "
        "account small enough to be charged the minimum.",
    )


@check(
    "Your safety net notices a version that charges every service level the same rate",
    concept="se.refactoring",
    feedback=NET,
)
def net_catches_rate(s):
    expect.true(
        failing_tests(s, faulty(one_rate_for_all)),
        "Every one of your tests passes against a version that charges advisory and execution-only "
        "accounts the discretionary rate. Pin a fee for each service level.",
    )


@check(
    "Both functions state what they accept and return",
    category="quality",
    concept="py.type_hints",
    feedback="`v` could have been a value, a volume or a version. A hint on every parameter and on the "
    "return value says what goes in and what comes out; the docstring adds the units.",
)
def typed(s):
    for function in production_functions(s):
        missing = untyped(function)
        expect.true(not missing, f"`{function.name}` is missing a type hint for: {', '.join(missing)}.")


@check(
    "A linter, and Tobias's review, have nothing to report",
    category="quality",
    concept="se.linting",
    feedback="A linter reports mechanical faults without running the code: an unused import, a one-letter "
    "name, a function with no docstring. Test functions are functions too, and their docstring is the "
    "place to say what behaviour they pin. In this module a submission does not pass while review notes "
    "remain.",
)
def review_is_clean(s):
    notes = review(s.source)
    expect.true(not notes, f"{len(notes)} note{'s' if len(notes) != 1 else ''} remain. " + "; ".join(notes[:5]) + ".")


# ---- hidden ---------------------------------------------------------------------------------


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.pure_functions",
    feedback="Hidden cases include the behaviour of the original that you may not like: an account whose "
    "service level is not in the schedule is left out of the result, silently. A refactoring preserves "
    "that; changing it is a separate, announced change with its own test. The hidden cases also check "
    "that the list of accounts and the accounts themselves are untouched, that two calls in a row give "
    "the same answer, and that very large and very small portfolios are charged as before.",
)
def unchanged_at_the_edges(s):
    book = [
        account("NAI-002", "custody", 900_000.00),
        account("OKA-001", "discretionary", 48_750_000.00),
        account("ZZZ-000", "", 10.0),
        account("HAR-007", "execution", 159_999.99),
        account("HAR-008", "execution", 160_000.00),
        account("HAR-009", "execution", 160_000.01),
        account("LIN-001", "advisory", 0.0),
        account("LIN-002", "Advisory", 5_000_000.00),
    ]
    expected = original_fees(book)
    first = s.expect_no_mutation("quarterly_fees", book)
    expect_fees(first, expected, "quarterly_fees(accounts)")
    expect_fees(s.call("quarterly_fees", book), expected, "quarterly_fees(accounts)")
    expect.close(s.call("quarterly_fee", 987_654_321.00, "advisory"), original_fee(987_654_321.00, "advisory"), tol=1e-6)
    expect.equal(sorted(s.var("FEE_SCHEDULE")), sorted(RATES), what="FEE_SCHEDULE")
