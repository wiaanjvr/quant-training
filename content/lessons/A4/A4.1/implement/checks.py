import ast
import builtins

from qcheck import CheckFailed, check, expect

UNCHANGED = (
    "A refactoring changes how the code is written and nothing about what it does. The recorded cases at "
    "the bottom of the starter are the behaviour of the original: run them after every step, and when "
    "one fails, look at the last line you touched."
)
BOUNDARY = (
    "Turning nested conditions into guard clauses means inverting each one, and the boundary is where "
    "an inversion goes wrong: the opposite of `<=` is `>`, not `>=`. The original accepts a value "
    "exactly at each limit."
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


def company(ticker, pe, debt_to_equity, market_cap_m):
    return {"ticker": ticker, "pe": pe, "debt_to_equity": debt_to_equity, "market_cap_m": market_cap_m}


RECORDED = [
    (company("NGB", 12.7, 0.49, 8432.8), True),
    (company("ALD", 18.0, 0.39, 4392.4), False),
    (company("HLD", None, 0.46, 4419.9), False),
    (company("KSC", 7.0, 1.63, 534.6), False),
    (company("TMH", 9.7, 0.31, 412.0), False),
    (company("MSG", 12.0, 1.40, 5200.0), True),
]


# ---- behaviour ------------------------------------------------------------------------------


@check("passes_screen gives the answers chk gave", concept="se.refactoring", feedback=UNCHANGED)
def same_answers(s):
    for record, expected in RECORDED:
        s.expect_call("passes_screen", record, returns=expected)


@check(
    "Values exactly at a limit, and companies with no P/E, are treated as before",
    category="edge",
    concept="se.refactoring",
    feedback=BOUNDARY + " A company with an undefined or non-positive P/E never passes.",
)
def limits_and_missing(s):
    s.expect_call("passes_screen", company("BRE", 15.0, 1.5, 500.0), returns=True)
    s.expect_call("passes_screen", company("BRE", 15.0, 0.2, 9000.0), returns=True)
    s.expect_call("passes_screen", company("BRE", 9.0, 1.5, 9000.0), returns=True)
    s.expect_call("passes_screen", company("BRE", 9.0, 0.2, 500.0), returns=True)
    s.expect_call("passes_screen", company("HXR", -2.8, 0.66, 1603.3), returns=False)
    s.expect_call("passes_screen", company("HXR", 0.0, 0.66, 1603.3), returns=False)
    s.expect_call("passes_screen", company("HLD", None, 0.10, 90000.0), returns=False)


@check("shortlist returns the tickers chk_all returned, in the same order", concept="se.refactoring", feedback=UNCHANGED)
def same_shortlist(s):
    s.expect_call("shortlist", [record for record, _ in RECORDED], returns=["NGB", "MSG"])
    s.expect_call("shortlist", [RECORDED[1][0], RECORDED[2][0]], returns=[])
    s.expect_call("shortlist", [], returns=[])


# ---- structure ------------------------------------------------------------------------------


@check(
    "The functions have names that say what they do",
    category="quality",
    concept="se.clean_code",
    feedback="The review asks for `passes_screen` and `shortlist`. A rename is finished when the old name "
    "is gone: a file that still defines `chk` has two names for one idea, and the next reader cannot "
    "know which to call.",
)
def renamed(s):
    s.fn("passes_screen")
    s.fn("shortlist")
    leftover = [name for name in ("chk", "chk_all") if s.has(name)]
    expect.true(
        not leftover,
        f"{' and '.join(f'`{name}`' for name in leftover)} still exist{'' if len(leftover) > 1 else 's'} in the file.",
    )
    for name, parameter in [("passes_screen", "company"), ("shortlist", "companies")]:
        found = [argument.arg for argument in node_of(s, name).args.args]
        expect.true(
            found == [parameter],
            f"`{name}` should take one parameter called `{parameter}`, but its parameters are {found}. "
            "A parameter's name is the first thing a caller reads.",
        )


@check(
    "Each limit is a named constant, and no function contains the number",
    category="quality",
    concept="se.clean_code",
    feedback="A number inside a condition says how much but not what. A module-level constant gives it a "
    "name, a unit and one place to change: `MAX_PE`, `MAX_DEBT_TO_EQUITY` and `MIN_MARKET_CAP_M`. The "
    "functions should then mention the names, never the numbers.",
)
def named_limits(s):
    for name, value in [("MAX_PE", 15), ("MAX_DEBT_TO_EQUITY", 1.5), ("MIN_MARKET_CAP_M", 500)]:
        expect.close(s.var(name), value, what=name)
    for function in functions(s):
        written = [number for number in numbers_in(function) if number in (15, 1.5, 500)]
        expect.true(
            not written,
            f"`{function.name}` still contains the number {written[0] if written else ''}. "
            "Use the constant that names it.",
        )


@check(
    "passes_screen uses guard clauses: no `if` inside another `if`",
    category="quality",
    concept="se.clean_code",
    feedback="A guard clause deals with one reason to stop and returns at once, so the next condition "
    "starts at the left margin instead of one level deeper. Five nested conditions become five flat "
    "ones, each of which can be read on its own.",
)
def guard_clauses(s):
    depth = if_depth(node_of(s, "passes_screen"))
    expect.true(depth <= 1, f"`passes_screen` has `if` statements nested {depth} deep. Flatten them into guard clauses.")


@check(
    "shortlist is a comprehension, not an index loop",
    category="quality",
    concept="py.comprehensions",
    feedback="`for i in range(len(l))` followed by `l[i]` is a loop over positions when what you want is "
    "the items. A list comprehension states the whole idea in one line: which items, and what to keep "
    "from each.",
)
def comprehension(s):
    node_of(s, "shortlist")
    expect.true(s.uses_comprehension(within="shortlist"), "`shortlist` does not use a comprehension.")
    expect.true(not s.uses_call("range", within="shortlist"), "`shortlist` still loops over `range(...)` and indexes the list.")


@check(
    "Both functions state what they accept and return",
    category="quality",
    concept="py.type_hints",
    feedback="`d` could have been anything. A hint on every parameter and on the return value tells the "
    "reader, and their editor, what goes in and what comes out before they read a line of the body.",
)
def typed(s):
    for name in ("passes_screen", "shortlist"):
        missing = untyped(node_of(s, name))
        expect.true(not missing, f"`{name}` is missing a type hint for: {', '.join(missing)}.")


@check(
    "A linter, and Tobias's review, have nothing to report",
    category="quality",
    concept="se.linting",
    feedback="These are the mechanical faults a linter finds without running the code: an import nobody "
    "uses, `!= None` where `is not None` is meant, `== True` on something that is already a condition, "
    "names of one letter, functions with no docstring. Clear them all: in this module a submission does "
    "not pass while review notes remain.",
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
    feedback="A hidden case runs many more companies through both functions: values a hair either side "
    "of each limit, whole numbers where the recorded cases had decimals, records carrying extra fields, "
    "and then checks that the records and the list are exactly as they were handed over. The functions "
    "should depend only on their arguments and change nothing.",
)
def wider_universe(s):
    def reference(record):
        pe = record["pe"]
        return pe is not None and 0 < pe <= 15 and record["debt_to_equity"] <= 1.5 and record["market_cap_m"] >= 500

    universe = [
        company("AAA", 15.01, 0.5, 900.0), company("BBB", 14.99, 1.51, 900.0), company("CCC", 14.99, 1.49, 499.99),
        company("DDD", 15, 1, 500), company("EEE", 1, 0, 100000), company("FFF", 0.01, 1.5, 500.0),
        company("GGG", None, 0.0, 500.0), company("HHH", -15.0, 1.5, 500.0), company("III", 3.2, 2.9, 12000.0),
        company("JJJ", 8.8, 0.9, 499.0), company("KKK", 8.8, 0.9, 501.0), company("LLL", 44.0, 0.1, 80000.0),
    ]
    for record in universe:
        record["sector"] = "Industrials"
        record["currency"] = "ZAR"
    for record in universe:
        s.expect_call("passes_screen", record, returns=reference(record))
        s.expect_no_mutation("passes_screen", record)
    expected = [record["ticker"] for record in universe if reference(record)]
    result = s.expect_no_mutation("shortlist", universe)
    expect.equal(result, expected, what="shortlist(companies)")
