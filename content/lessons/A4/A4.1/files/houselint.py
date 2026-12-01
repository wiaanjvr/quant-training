"""houselint: a very small linter, so that you can see what a linter is.

    from houselint import lint
    for finding in lint(source_text):
        print(finding)

A linter reads source code without running it. It parses the text into a syntax tree (the `ast`
module) and walks the tree looking for patterns that are usually mistakes. Real linters such as Ruff,
Flake8 and Pylint do the same with hundreds of rules; this one has eight.
"""

import ast
import builtins

BUILTIN_NAMES = {name for name in dir(builtins) if name.islower() and not name.startswith("_")}
LOOP_NAMES = {"i", "j", "k", "n", "x", "y", "_"}


class _Linter(ast.NodeVisitor):
    """Walks a syntax tree once and collects (line, message) findings."""

    def __init__(self) -> None:
        self.findings: list[tuple[int, str]] = []
        self.imported: dict[str, int] = {}
        self.used: set[str] = set()

    def report(self, node: ast.AST, message: str) -> None:
        """Record a finding against the line the node starts on."""
        self.findings.append((getattr(node, "lineno", 0), message))

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self.imported[(alias.asname or alias.name).split(".")[0]] = node.lineno

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            self.imported[alias.asname or alias.name] = node.lineno

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        for argument in [*node.args.args, *node.args.kwonlyargs]:
            if argument.arg in BUILTIN_NAMES:
                self.report(node, f"parameter `{argument.arg}` hides the built-in `{argument.arg}`")
        for default in node.args.defaults:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.report(default, "mutable default argument: it is created once and shared by every call")
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if not isinstance(node.ctx, ast.Store):
            self.used.add(node.id)
        elif node.id in BUILTIN_NAMES:
            self.report(node, f"`{node.id}` hides the built-in `{node.id}`")
        elif len(node.id) == 1 and node.id not in LOOP_NAMES:
            self.report(node, f"`{node.id}` is a one-letter name: it does not say what it holds")

    def visit_Compare(self, node: ast.Compare) -> None:
        for operator, right in zip(node.ops, node.comparators):
            if isinstance(operator, (ast.Eq, ast.NotEq)) and isinstance(right, ast.Constant):
                if right.value is None:
                    self.report(node, "comparison with None using `==` or `!=`: use `is None` or `is not None`")
                elif right.value is True or right.value is False:
                    self.report(node, f"comparison with {right.value}: a condition is already true or false")
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.type is None:
            self.report(node, "bare `except:` catches every error, including the ones you did not expect")
        elif all(isinstance(statement, ast.Pass) for statement in node.body):
            self.report(node, "this `except` discards the error without a trace")
        self.generic_visit(node)


def lint(source: str) -> list[str]:
    """Return the findings for `source`, as 'line N: message' strings in line order."""
    linter = _Linter()
    linter.visit(ast.parse(source))
    for name, line in linter.imported.items():
        if name not in linter.used:
            linter.findings.append((line, f"`{name}` is imported but never used"))
    unique = sorted(set(linter.findings))
    return [f"line {line}: {message}" for line, message in unique]
