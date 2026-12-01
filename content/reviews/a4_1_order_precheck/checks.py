import ast
import builtins

from qcheck import CheckFailed, check, expect

UNCHANGED = (
    "The tidy version must make the same decision as the original for every order. Check each inverted "
    "condition against the original: the opposite of `<=` is `>`, and the questions must be asked in "
    "the same order."
)

SHADOWABLE = {
    name
    for name in dir(builtins)
    if not name.startswith("_") and name.islower() and name not in {"copyright", "credits", "license", "exit", "quit"}
}
LOOP_NAMES = {"i", "j", "k", "n", "x", "y", "t", "w", "r", "p", "_"}


def review(source):
    """The mechanical faults Tobias's static review reports, as 'line N: note' strings."""
    notes, imported, used = [], {}, set()
    tree = ast.parse(source)
    for node in ast.walk(tree):
        line = getattr(node, "lineno", 0)
        if isinstance(node, ast.Import):
            imported.update({(alias.asname or alias.name).split(".")[0]: line for alias in node.names})
        elif isinstance(node, ast.ImportFrom) and node.module != "__future__":
            imported.update({alias.asname or alias.name: line for alias in node.names})
        elif isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Store):
            used.add(node.id)
        elif isinstance(node, ast.Name) and node.id in SHADOWABLE:
            notes.append((line, f"`{node.id}` hides the built-in of the same name"))
        elif isinstance(node, ast.Name) and len(node.id) == 1 and node.id not in LOOP_NAMES:
            notes.append((line, f"`{node.id}` is a one-letter name that does not say what it holds"))
        elif isinstance(node, ast.Compare):
            for operator, right in zip(node.ops, node.comparators):
                if isinstance(operator, (ast.Eq, ast.NotEq)) and isinstance(right, ast.Constant):
                    if right.value is None:
                        notes.append((line, "a comparison with None uses `==` or `!=` where `is` is meant"))
                    elif right.value is True or right.value is False:
                        notes.append((line, f"a comparison with {right.value} is redundant"))
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            notes.append((line, "a bare `except:` catches every error"))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            if not ast.get_docstring(node) and not node.name.startswith("_"):
                notes.append((node.lineno, f"`{node.name}` has no docstring"))
            for argument in node.args.args:
                if argument.arg in SHADOWABLE:
                    notes.append((node.lineno, f"parameter `{argument.arg}` hides the built-in of the same name"))
    notes += [(line, f"`{name}` is imported but never used") for name, line in imported.items() if name not in used]
    return [f"line {line}: {text}" for line, text in sorted(set(notes))]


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


def order(ticker, quantity, price, approved=False):
    return {"ticker": ticker, "quantity": quantity, "price": price, "approved": approved}


RESTRICTED = {"HLD", "KSC"}


def function_node(s):
    node = s.function_node("may_send")
    if node is None:
        raise CheckFailed("I could not find a function called `may_send` in your code.")
    return node


@check("Ordinary orders get the decision they got before", concept="se.refactoring", feedback=UNCHANGED)
def same_decisions(s):
    s.expect_call("may_send", order("NGB", 900, 202.85), RESTRICTED, returns=True)
    s.expect_call("may_send", order("NGB", 2_000, 202.85), RESTRICTED, returns=False)
    s.expect_call("may_send", order("NGB", 2_000, 202.85, approved=True), RESTRICTED, returns=True)
    s.expect_call("may_send", order("ALD", 100, 66.43, approved=True), RESTRICTED, returns=True)


@check(
    "An order worth exactly 250,000, and an order for nothing, are treated as before",
    category="edge",
    concept="se.refactoring",
    feedback=UNCHANGED + " An order worth exactly the threshold does not need approval; an order of zero or "
    "fewer shares is never sent, approved or not.",
)
def exact_threshold(s):
    s.expect_call("may_send", order("MSG", 5_000, 50.00), RESTRICTED, returns=True)
    s.expect_call("may_send", order("MSG", 5_000, 50.01), RESTRICTED, returns=False)
    s.expect_call("may_send", order("MSG", 0, 50.00, approved=True), RESTRICTED, returns=False)
    s.expect_call("may_send", order("MSG", -200, 50.00, approved=True), RESTRICTED, returns=False)


@check(
    "A restricted ticker is refused even when the order is approved",
    category="edge",
    concept="se.refactoring",
    feedback="The original asks its questions in a fixed order, and the restricted list comes before "
    "approval. Guard clauses must keep that order: an approval is permission to trade in size, not "
    "permission to trade a restricted share.",
)
def restricted_wins(s):
    s.expect_call("may_send", order("HLD", 50, 46.14), RESTRICTED, returns=False)
    s.expect_call("may_send", order("KSC", 90_000, 31.20, approved=True), RESTRICTED, returns=False)
    s.expect_call("may_send", order("KSC", 90_000, 31.20, approved=True), set(), returns=True)


@check(
    "One clear name, one named threshold, and no `if` inside another",
    category="quality",
    concept="se.clean_code",
    feedback="Three things make the function reviewable: a name and parameters that say what they are, "
    "the threshold as `MAX_UNAPPROVED_VALUE` at module level so that the number is not buried in a "
    "condition, and guard clauses so that each reason to refuse stands on its own line at the margin.",
)
def flat_and_named(s):
    node = function_node(s)
    expect.true(not s.has("ok"), "`ok` still exists. A rename is finished when the old name is gone.")
    parameters = [argument.arg for argument in node.args.args]
    expect.true(
        parameters == ["order", "restricted"],
        f"`may_send` should take the parameters ['order', 'restricted'], but it takes {parameters}.",
    )
    expect.close(s.var("MAX_UNAPPROVED_VALUE"), 250_000, what="MAX_UNAPPROVED_VALUE")
    written = [
        child.value for child in ast.walk(node) if isinstance(child, ast.Constant) and child.value == 250_000
    ]
    expect.true(not written, "`may_send` still contains the number 250000. Use the constant.")
    depth = if_depth(node)
    expect.true(depth <= 1, f"`may_send` has `if` statements nested {depth} deep. Flatten them into guard clauses.")


@check(
    "A docstring, type hints, and nothing for the review to report",
    category="quality",
    concept="se.clean_code",
    feedback="`o` and `r` told the reader nothing. A docstring says what the function decides, hints say "
    "what goes in and comes out, and a linter should find nothing left: no `== True`, no one-letter "
    "names. A drill for this module does not pass while review notes remain.",
)
def documented(s):
    node = function_node(s)
    missing = [argument.arg for argument in node.args.args if argument.annotation is None]
    if node.returns is None:
        missing.append("the return type")
    expect.true(not missing, f"`may_send` is missing a type hint for: {', '.join(missing)}.")
    notes = review(s.source)
    expect.true(not notes, f"{len(notes)} note{'s' if len(notes) != 1 else ''} remain. " + "; ".join(notes[:5]) + ".")
