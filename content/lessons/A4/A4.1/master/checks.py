import ast
import builtins

from qcheck import CheckFailed, check, expect

UNCHANGED = (
    "A refactoring changes how the code is written and nothing about what it does: the same holdings in, "
    "the same lines out, character for character and in the same order. Record what the original does "
    "before you change it, and compare after every step."
)
NET = (
    "A characterisation test calls `concentration_report` with holdings you chose and asserts the exact "
    "list of lines the original gives. A net worth having pins a real report, a weight sitting exactly "
    "on each limit, a holding in another currency, and the cases the original handles strangely."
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


USD_RATES = {"USD": 1.0, "GBP": 1.27, "EUR": 1.08, "ZAR": 0.055}
BUSINESS_NUMBERS = (1.27, 1.08, 0.055, 0.1, 0.2, 0.3)
MAX_FUNCTION_LINES = 15
MAX_NESTING = 2


def original_report(holdings, rates=USD_RATES, warning=0.1, breach=0.2, sector_limit=0.3):
    """What the original `rpt` returns, step for step. The keyword arguments let a check move a limit."""
    converted = [item["value"] * rates[item["currency"]] if item["currency"] in rates else 0 for item in holdings]
    total = 0
    for value in converted:
        total = total + value
    lines = []
    if total > 0:
        for item, value in zip(holdings, converted):
            weight = value / total
            if weight > warning:
                level = "BREACH" if weight > breach else "WARNING"
                lines.append(item["ticker"] + " " + level + " " + str(round(weight * 100, 1)) + "%")
        sectors = {}
        for item, value in zip(holdings, converted):
            sectors[item["sector"]] = sectors[item["sector"]] + value if item["sector"] in sectors else value
        for name, value in sectors.items():
            if value / total > sector_limit:
                lines.append("SECTOR " + name + " " + str(round(value / total * 100, 1)) + "%")
    return lines


def breach_limit_moved(holdings):
    return original_report(holdings, breach=0.25)


def no_conversion(holdings):
    return original_report(holdings, rates={currency: 1.0 for currency in USD_RATES})


def holding(ticker, sector, currency, value):
    return {"ticker": ticker, "sector": sector, "currency": currency, "value": value}


OKAFOR = [
    holding("ALD", "Technology", "USD", 1_250_000.00),
    holding("BWS", "Technology", "GBP", 480_000.00),
    holding("NGB", "Consumer Staples", "USD", 610_000.00),
    holding("DVR", "Industrials", "ZAR", 9_500_000.00),
    holding("HLD", "Technology", "EUR", 350_000.00),
    holding("MSG", "Utilities", "USD", 1_400_000.00),
    holding("KSC", "Financials", "USD", 300_000.00),
]


def report(s, holdings):
    result = s.call("concentration_report", holdings)
    if result is None:
        raise CheckFailed("`concentration_report` returned None. It must return the list of lines.")
    expect.is_type(result, list, what="concentration_report(holdings)")
    return result


def expect_report(s, holdings, expected, what="concentration_report(holdings)"):
    lines = report(s, holdings)
    for index, wanted in enumerate(expected):
        if index >= len(lines):
            raise CheckFailed(f"`{what}` should have {len(expected)} lines, but it has {len(lines)}: {lines}.")
        if lines[index] != wanted:
            raise CheckFailed(f"Line {index + 1} of `{what}` should be {wanted!r}, but yours is {lines[index]!r}.")
    expect.true(len(lines) == len(expected), f"`{what}` should have {len(expected)} lines, but it has {len(lines)}: {lines}.")


def production_functions(s):
    """Top-level functions that are not tests."""
    return [node for node in s.tree.body if isinstance(node, ast.FunctionDef) and not node.name.startswith("test_")]


def block_depth(node, depth=0):
    """Deepest nesting of `if`, `for`, `while`, `with` and `try` blocks under `node`. An `elif` does not nest."""
    deepest = depth
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.If, ast.For, ast.While, ast.With, ast.Try)):
            continues = isinstance(node, ast.If) and isinstance(child, ast.If) and node.orelse == [child]
            deepest = max(deepest, block_depth(child, depth if continues else depth + 1))
        else:
            deepest = max(deepest, block_depth(child, depth))
    return deepest


def failing_tests(s, replace=None):
    return [(name, message) for name, passed, message in s.run_tests(replace) if not passed]


# ---- behaviour ------------------------------------------------------------------------------


@check("Last Friday's report is unchanged, line for line", concept="se.refactoring", feedback=UNCHANGED)
def same_report(s):
    expect_report(
        s,
        OKAFOR,
        [
            "ALD BREACH 24.7%",
            "BWS WARNING 12.0%",
            "NGB WARNING 12.0%",
            "DVR WARNING 10.3%",
            "MSG BREACH 27.6%",
            "SECTOR Technology 44.1%",
        ],
        "concentration_report(last Friday's holdings)",
    )


@check(
    "A portfolio with nothing over a limit, and an empty one, report nothing",
    category="edge",
    concept="se.refactoring",
    feedback=UNCHANGED,
)
def nothing_to_report(s):
    expect_report(s, [], [], "concentration_report([])")
    spread = [holding(f"T{index:02d}", f"Sector {index % 4}", "USD", 50_000.0) for index in range(12)]
    expect_report(s, spread, [], "concentration_report(twelve equal positions in four sectors)")


@check(
    "A weight exactly on a limit is treated as the original treats it",
    category="edge",
    concept="se.refactoring",
    feedback="The original flags a weight that is above a limit, not one that is exactly on it. When "
    "conditions are restructured, `>` and `>=` are the easiest thing in the world to exchange, and only a "
    "case sitting exactly on the limit can tell them apart.",
)
def exact_limits(s):
    book = [
        holding("AAA", "Energy", "USD", 100.0),
        holding("BBB", "Energy", "USD", 200.0),
        holding("CCC", "Materials", "USD", 90.0),
        holding("DDD", "Healthcare", "USD", 610.0),
    ]
    expect_report(
        s,
        book,
        ["BBB WARNING 20.0%", "DDD BREACH 61.0%", "SECTOR Healthcare 61.0%"],
        "concentration_report(positions of exactly 10% and 20%, and a sector of exactly 30%)",
    )


# ---- structure ------------------------------------------------------------------------------


@check(
    "The work is divided into small functions with shallow control flow",
    category="quality",
    concept="se.clean_code",
    feedback="The brief sets three measurable limits: at least three functions besides the tests, none "
    "longer than 15 lines from `def` to its last line, and no `if`, `for`, `while`, `with` or `try` "
    "nested more than two deep. They are a proxy for the real criterion: each function does one job "
    "that its name states. Look for a step you could name (convert one holding, total a sector, word "
    "one line) and give it a function.",
)
def small_functions(s):
    s.fn("concentration_report")
    expect.true(not s.has("rpt"), "`rpt` still exists. The public name is now `concentration_report`.")
    found = production_functions(s)
    expect.true(
        len(found) >= 3,
        f"I found {len(found)} function{'s' if len(found) != 1 else ''} besides your tests. One function "
        "is still doing every job.",
    )
    for function in found:
        length = (function.end_lineno or function.lineno) - function.lineno + 1
        expect.true(length <= MAX_FUNCTION_LINES, f"`{function.name}` is {length} lines long; the limit is {MAX_FUNCTION_LINES}.")
        depth = block_depth(function)
        expect.true(depth <= MAX_NESTING, f"`{function.name}` nests its control flow {depth} deep; the limit is {MAX_NESTING}.")


@check(
    "Every rate and limit is named once, outside the functions",
    category="quality",
    concept="se.clean_code",
    feedback="The original writes each exchange rate three times and each limit as a bare number. Give "
    "every one a name, or a place in one named table, at module level, with a comment stating its "
    "units. Then no function contains a rate or a limit, and changing one is a single edit.",
)
def named_numbers(s):
    for function in ast.walk(s.tree):
        if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)) and not function.name.startswith("test_"):
            written = [number for number in numbers_in(function) if number in BUSINESS_NUMBERS]
            expect.true(
                not written,
                f"`{function.name}` still contains the number {written[0] if written else ''}. "
                "Name it at module level.",
            )
    module_level = [node for node in s.tree.body if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    written = [number for node in module_level for number in numbers_in(node)]
    for number in BUSINESS_NUMBERS:
        count = written.count(number)
        expect.true(
            count <= 1,
            f"The number {number} is written {count} times at module level; it should be written exactly once.",
        )


@check(
    "Every function states what it accepts and returns",
    category="quality",
    concept="py.type_hints",
    feedback="`h` could have been anything. Every function besides the tests should carry a hint on each "
    "parameter and on its return value, and a docstring that gives the units: a weight as a decimal, a "
    "value in US dollars.",
)
def typed(s):
    for function in production_functions(s):
        missing = untyped(function)
        expect.true(not missing, f"`{function.name}` is missing a type hint for: {', '.join(missing)}.")


@check(
    "A linter, and Tobias's review, have nothing to report",
    category="quality",
    concept="se.linting",
    feedback="A linter reports mechanical faults without running the code: unused imports, one-letter "
    "names, a function with no docstring, a function too long to read. Test functions are functions "
    "too. In this module a submission does not pass while review notes remain.",
)
def review_is_clean(s):
    notes = review(s.source)
    expect.true(not notes, f"{len(notes)} note{'s' if len(notes) != 1 else ''} remain. " + "; ".join(notes[:5]) + ".")


@check(
    "Your safety net holds against the original and against your version, and it bites",
    concept="se.refactoring",
    feedback=NET,
)
def net_holds_and_bites(s):
    tests = s.tests()
    expect.true(
        len(tests) >= 3,
        f"I found {len(tests)} test function{'s' if len(tests) != 1 else ''}. Write at least three, each "
        "named `test_...`, each pinning one thing the original does.",
    )
    for name, message in failing_tests(s, {"concentration_report": original_report}):
        raise CheckFailed(
            f"`{name}` fails against the original behaviour ({message}). A characterisation test records "
            "what the code does today, whether or not you think it should."
        )
    for name, message in failing_tests(s):
        raise CheckFailed(
            f"`{name}` passes against the original but fails against your version ({message}). "
            "The net has done its job: the behaviour changed."
        )
    expect.true(
        failing_tests(s, {"concentration_report": breach_limit_moved}),
        "Every one of your tests passes against a version whose breach limit has moved from 20% to 25%. "
        "Pin a position between the two.",
    )
    expect.true(
        failing_tests(s, {"concentration_report": no_conversion}),
        "Every one of your tests passes against a version that never converts currencies. Pin a "
        "portfolio in which a holding in pounds, euros or rand changes who is over a limit.",
    )


# ---- hidden ---------------------------------------------------------------------------------


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.refactoring",
    feedback="Hidden cases are the things the original does that you might have preferred it not to. A "
    "holding in a currency it has no rate for is valued at zero and never flagged. A portfolio whose "
    "total is zero or negative reports nothing at all. Sector lines appear in the order the sectors "
    "were first met. A refactoring keeps every one of these; whether they are right is a question for "
    "Ingrid, answered in a separate change.",
)
def quirks_preserved(s):
    books = [
        [holding("AAA", "Energy", "CHF", 900.0), holding("BBB", "Energy", "USD", 100.0)],
        [holding("AAA", "Energy", "JPY", 5_000_000.0), holding("BBB", "Utilities", "GBP", 40.0), holding("CCC", "Energy", "EUR", 60.0)],
        [holding("AAA", "Energy", "CHF", 900.0)],
        [holding("AAA", "Energy", "USD", -50.0)],
        [holding("AAA", "Energy", "USD", 500.0), holding("CASH", "Cash", "USD", -500.0)],
        [holding("AAA", "Energy", "USD", 500.0), holding("CASH", "Cash", "USD", -900.0)],
        [holding("AAA", "Energy", "USD", 500.0), holding("CASH", "Cash", "USD", -100.0), holding("BBB", "Utilities", "ZAR", 2000.0)],
        [holding("ZZZ", "Utilities", "USD", 40.0), holding("MMM", "Energy", "USD", 35.0), holding("AAA", "Utilities", "USD", 25.0)],
        [holding("AAA", "Energy", "usd", 100.0), holding("BBB", "Materials", "USD", 100.0)],
    ]
    for book in books:
        expect_report(s, book, original_report(book))


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.pure_functions",
    feedback="A hidden case calls the report for several different portfolios, some of them twice, and "
    "then looks at the holdings it handed over. The report must depend only on its argument: nothing "
    "carried over from the previous call, nothing read from the sample data at the bottom of the file, "
    "and no holding altered or reordered along the way.",
)
def pure_report(s):
    large = [
        holding(f"T{index:03d}", ["Technology", "Energy", "Utilities", "Financials"][index % 4],
                ["USD", "GBP", "EUR", "ZAR"][index % 4], 1_000.0 * (1 + index % 7) * (40 if index % 4 == 3 else 1))
        for index in range(60)
    ]
    concentrated = [holding("ALD", "Technology", "GBP", 730_000.0), holding("NGB", "Consumer Staples", "USD", 270_000.0)]
    for book in (large, concentrated, OKAFOR, concentrated, large):
        result = s.expect_no_mutation("concentration_report", book)
        expected = original_report(book)
        expect.true(result == expected, "the report differs from the original's")
