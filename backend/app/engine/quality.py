"""Code review notes: a small static analysis pass over the player's source.

These are delivered in-fiction as Tobias Harrow's review comments. At the
Apprentice and Junior tiers they are advisory; from the Quantitative Analyst
tier a challenge can make them count (``quality: {required: true}``).
Each note says what was seen and why a professional would change it.
"""

from __future__ import annotations

import ast
import builtins
from dataclasses import asdict, dataclass

SHADOWABLE = {
    name
    for name in dir(builtins)
    if not name.startswith("_") and name.islower() and name not in {"copyright", "credits", "license", "exit", "quit"}
}
LOOP_NAMES = {"i", "j", "k", "n", "x", "y", "t", "w", "r", "p", "_"}


@dataclass
class Note:
    rule: str
    line: int
    message: str
    why: str

    def to_dict(self) -> dict:
        return asdict(self)


class _Reviewer(ast.NodeVisitor):
    def __init__(self, options: dict[str, bool]):
        self.options = options
        self.notes: list[Note] = []
        self._imported: dict[str, int] = {}
        self._used: set[str] = set()
        self._short_ok: set[str] = set()
        self._function_depth = 0

    def add(self, rule: str, node: ast.AST, message: str, why: str) -> None:
        if not any(n.rule == rule and n.line == getattr(node, "lineno", 0) for n in self.notes):
            self.notes.append(Note(rule, getattr(node, "lineno", 0), message, why))

    # ---- names -----------------------------------------------------------------
    def _check_binding(self, name: str, node: ast.AST) -> None:
        if name in SHADOWABLE:
            self.add(
                "shadowed_builtin",
                node,
                f"`{name}` is the name of a Python built-in.",
                f"After this line, `{name}` no longer refers to the built-in in this scope, so a later call to "
                f"`{name}(...)` fails in a confusing way. Choose a name that says what the value is.",
            )
        elif len(name) == 1 and name.islower() and name not in LOOP_NAMES and name not in self._short_ok:
            # A single capital letter is mathematical notation (X for a data matrix, W for weights), which the
            # mathematics lessons teach deliberately; only lower-case single letters are flagged.
            self.add(
                "terse_name",
                node,
                f"`{name}` does not say what it holds.",
                "A colleague reading this in six months should not have to trace the code to learn what a "
                "variable means. Names such as `price` or `weight` cost nothing.",
            )

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Store):
            self._check_binding(node.id, node)
        else:
            self._used.add(node.id)
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        for target in ast.walk(node.target):
            if isinstance(target, ast.Name):
                self._short_ok.add(target.id)
        self.generic_visit(node)

    def visit_comprehension(self, node: ast.comprehension) -> None:
        for target in ast.walk(node.target):
            if isinstance(target, ast.Name):
                self._short_ok.add(target.id)
        self.generic_visit(node)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        for arg in node.args.args:
            self._short_ok.add(arg.arg)
        self.generic_visit(node)

    # ---- imports -----------------------------------------------------------------
    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self._imported[(alias.asname or alias.name).split(".")[0]] = node.lineno

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module == "__future__":
            return  # compiler directives, not names the code is expected to use
        for alias in node.names:
            if alias.name == "*":
                self.add(
                    "star_import",
                    node,
                    f"`from {node.module} import *` brings in every name from the module.",
                    "Nobody reading the file can tell where a name came from, and a later import can silently "
                    "replace an earlier one. Import the names you use, or the module itself.",
                )
            else:
                self._imported[alias.asname or alias.name] = node.lineno

    # ---- functions -----------------------------------------------------------------
    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        for default in [*node.args.defaults, *[d for d in node.args.kw_defaults if d is not None]]:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.add(
                    "mutable_default",
                    default,
                    f"`{node.name}` has a mutable default argument.",
                    "A default value is created once, when the function is defined, and shared by every call. "
                    "Anything one call adds to it is still there on the next call. Use `None` as the default "
                    "and create the list or dict inside the function.",
                )
        for arg in [*node.args.args, *node.args.kwonlyargs]:
            if arg.arg in SHADOWABLE:
                self.add(
                    "shadowed_builtin",
                    node,
                    f"Parameter `{arg.arg}` of `{node.name}` is the name of a Python built-in.",
                    f"Inside the function, `{arg.arg}` now refers to the argument, hiding the built-in.",
                )
        nested = self._function_depth > 0
        if self.options.get("docstrings") and not nested and not ast.get_docstring(node) and not node.name.startswith("_"):
            self.add(
                "missing_docstring",
                node,
                f"`{node.name}` has no docstring.",
                "The first line under `def` should say what the function returns and in what units "
                "(a decimal return, a percentage, basis points?). Unit confusion is among the most expensive "
                "classes of error in finance.",
            )
        body_lines = (node.end_lineno or node.lineno) - node.lineno
        if body_lines > 45:
            self.add(
                "long_function",
                node,
                f"`{node.name}` is {body_lines} lines long.",
                "A function that does several jobs is hard to test and hard to reuse. Look for a step with a "
                "clear name and move it into its own function.",
            )
        self._function_depth += 1
        self.generic_visit(node)
        self._function_depth -= 1

    visit_AsyncFunctionDef = visit_FunctionDef

    # ---- statements -----------------------------------------------------------------
    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        swallows = all(isinstance(s, ast.Pass) for s in node.body)
        if node.type is None:
            self.add(
                "bare_except",
                node,
                "A bare `except:` catches every error, including ones you never anticipated.",
                "It hides bugs: a typo inside the `try` block is swallowed along with the error you expected. "
                "Name the exception you are prepared to handle.",
            )
        elif swallows:
            self.add(
                "silent_except",
                node,
                "This `except` block discards the error without a trace.",
                "A silently skipped record becomes a wrong number in a client report with nothing to explain it. "
                "At minimum, record what was skipped and why.",
            )
        self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare) -> None:
        for op, comparator in zip(node.ops, node.comparators):
            if isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(comparator, ast.Constant):
                if comparator.value is None:
                    self.add(
                        "none_comparison",
                        node,
                        "Comparing with None using `==`.",
                        "`is None` asks whether the value is the one None object, which is what you mean. "
                        "`==` can be redefined by a class (NumPy arrays and pandas objects do so) and then "
                        "returns something other than True or False.",
                    )
                elif comparator.value is True or comparator.value is False:
                    self.add(
                        "bool_comparison",
                        node,
                        f"Comparing with {comparator.value} is redundant.",
                        "A condition is already true or false. `if is_listed:` reads better than "
                        "`if is_listed == True:`.",
                    )
        self.generic_visit(node)


def review(code: str, options: dict[str, bool] | None = None) -> list[dict]:
    """Return review notes for ``code``. Unparseable code yields none (the error tutor handles it)."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    reviewer = _Reviewer(options or {})
    reviewer.visit(tree)
    for name, line in reviewer._imported.items():
        if name not in reviewer._used:
            reviewer.notes.append(
                Note(
                    "unused_import",
                    line,
                    f"`{name}` is imported but never used.",
                    "Unused imports slow start-up and mislead readers about what the code depends on.",
                )
            )
    reviewer.notes.sort(key=lambda n: n.line)
    return [n.to_dict() for n in reviewer.notes[:8]]
