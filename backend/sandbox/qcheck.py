"""qcheck: the assessment vocabulary used by every `checks.py` in the curriculum.

A checks file registers functions with ``@check``. Each receives a ``Submission``
(the player's namespace, source and output) and uses ``expect`` to make claims.
Failures raise ``CheckFailed`` with a message written for a learner: what was
called, what was expected, what came back, and a nudge about the usual cause.

Hidden checks never leak their inputs. When one fails the player sees only the
author-written ``feedback`` (concept-level guidance) and the kind of failure.
"""

from __future__ import annotations

import ast
import contextlib
import copy
import io
import math
import reprlib
import time
from dataclasses import dataclass, field
from typing import Any, Callable

CATEGORIES = ("correctness", "edge", "numerical", "efficiency", "quality")

_repr = reprlib.Repr()
_repr.maxstring = 80
_repr.maxother = 80
_repr.maxlist = 8
_repr.maxtuple = 8
_repr.maxdict = 6
_repr.maxset = 8


def short(value: Any) -> str:
    """A compact, learner-friendly repr."""
    try:
        return _repr.repr(value)
    except Exception:  # pragma: no cover - exotic objects
        return f"<{type(value).__name__}>"


def type_name(value: Any) -> str:
    return type(value).__name__


class CheckFailed(Exception):
    """A check's claim did not hold. The message is shown to the player.

    ``raised`` names the exception type when the failure was the player's code
    raising, so hidden checks can say what kind of failure occurred without
    revealing the input that caused it.
    """

    def __init__(self, message: str, raised: str | None = None):
        super().__init__(message)
        self.raised = raised


@dataclass
class Check:
    id: str
    title: str
    fn: Callable[["Submission"], None]
    category: str = "correctness"
    hidden: bool = False
    concept: str | None = None
    feedback: str | None = None
    points: int = 1


REGISTRY: list[Check] = []


def check(
    title: str,
    *,
    category: str = "correctness",
    hidden: bool = False,
    concept: str | None = None,
    feedback: str | None = None,
    points: int = 1,
    id: str | None = None,
):
    """Register an assessment check.

    category  one of CATEGORIES
    hidden    inputs and specifics are withheld from the player
    concept   the concept id this check is evidence for
    feedback  concept-level guidance shown when the check fails (required for hidden checks)
    """
    if category not in CATEGORIES:
        raise ValueError(f"unknown check category {category!r}")

    def decorator(fn: Callable[["Submission"], None]):
        REGISTRY.append(
            Check(
                id=id or fn.__name__,
                title=title,
                fn=fn,
                category=category,
                hidden=hidden,
                concept=concept,
                feedback=feedback,
                points=points,
            )
        )
        return fn

    return decorator


def _call_text(name: str, args: tuple, kwargs: dict) -> str:
    parts = [short(a) for a in args] + [f"{k}={short(v)}" for k, v in kwargs.items()]
    return f"{name}({', '.join(parts)})"


def _is_number(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


class _Expect:
    """Claims about values. Every failure message names what was evaluated."""

    def true(self, condition: Any, message: str) -> None:
        if not condition:
            raise CheckFailed(message)

    def equal(self, actual: Any, expected: Any, what: str = "the result") -> None:
        if actual is None and expected is not None:
            raise CheckFailed(
                f"`{what}` should give {short(expected)}, but it gave None. "
                "A function with no `return` statement returns None."
            )
        if type(actual) is not type(expected) and not (_is_number(actual) and _is_number(expected)):
            if actual == expected:
                return
            raise CheckFailed(
                f"`{what}` should give {short(expected)} ({type_name(expected)}), "
                f"but it gave {short(actual)} ({type_name(actual)})."
            )
        if actual != expected:
            raise CheckFailed(f"`{what}` should give {short(expected)}, but it gave {short(actual)}.")

    def close(
        self,
        actual: Any,
        expected: float,
        tol: float = 1e-9,
        rel: float | None = None,
        what: str = "the result",
    ) -> None:
        if actual is None:
            raise CheckFailed(
                f"`{what}` should give {expected!r}, but it gave None. "
                "A function with no `return` statement returns None."
            )
        if not _is_number(actual):
            # numpy scalars are fine; anything else is the wrong kind of value
            try:
                actual = float(actual)
                if isinstance(actual, bool):
                    raise TypeError
            except (TypeError, ValueError):
                raise CheckFailed(
                    f"`{what}` should give a number close to {expected!r}, "
                    f"but it gave {short(actual)} ({type_name(actual)})."
                ) from None
        if math.isnan(actual):
            raise CheckFailed(f"`{what}` should give {expected!r}, but it gave nan (not a number).")
        allowed = tol if rel is None else max(tol, rel * abs(expected))
        if abs(actual - expected) > allowed:
            raise CheckFailed(f"`{what}` should give {expected!r}, but it gave {actual!r}.")

    def seq_close(self, actual: Any, expected: list, tol: float = 1e-9, what: str = "the result") -> None:
        try:
            values = list(actual)
        except TypeError:
            raise CheckFailed(
                f"`{what}` should give a sequence of {len(expected)} numbers, "
                f"but it gave {short(actual)} ({type_name(actual)})."
            ) from None
        if len(values) != len(expected):
            raise CheckFailed(
                f"`{what}` should have {len(expected)} items, but it has {len(values)}: {short(values)}."
            )
        for i, (a, e) in enumerate(zip(values, expected)):
            self.close(a, e, tol=tol, what=f"{what}[{i}]")

    def is_type(self, actual: Any, expected_type: type | tuple, what: str = "the result") -> None:
        if isinstance(actual, bool) and expected_type in (int, float, (int, float)):
            raise CheckFailed(f"`{what}` should be a number, but it is {actual!r} (bool).")
        if not isinstance(actual, expected_type):
            names = (
                " or ".join(t.__name__ for t in expected_type)
                if isinstance(expected_type, tuple)
                else expected_type.__name__
            )
            raise CheckFailed(
                f"`{what}` should be of type {names}, but it is {short(actual)} ({type_name(actual)})."
            )

    def raises(self, exc_type: type | tuple, fn: Callable, *args, what: str | None = None, **kwargs) -> BaseException:
        label = what or _call_text(getattr(fn, "__name__", "the function"), args, kwargs)
        names = (
            " or ".join(t.__name__ for t in exc_type) if isinstance(exc_type, tuple) else exc_type.__name__
        )
        try:
            result = fn(*args, **kwargs)
        except exc_type as exc:  # type: ignore[misc]
            return exc
        except Exception as exc:
            raise CheckFailed(
                f"`{label}` should raise {names}, but it raised {type_name(exc)}: {exc}"
            ) from None
        raise CheckFailed(f"`{label}` should raise {names}, but it returned {short(result)}.")


expect = _Expect()


@dataclass
class Submission:
    """Everything a check can inspect about one submission."""

    ns: dict
    source: str
    stdout: str = ""
    _tree: ast.AST | None = field(default=None, repr=False)

    # ---- names -------------------------------------------------------------
    def has(self, name: str) -> bool:
        return name in self.ns

    def var(self, name: str) -> Any:
        if name not in self.ns:
            raise CheckFailed(
                f"I could not find a variable called `{name}`. Check the spelling "
                "(Python is case-sensitive) and that it is assigned at the top level of your file."
            )
        return self.ns[name]

    def fn(self, name: str) -> Callable:
        if name not in self.ns:
            raise CheckFailed(
                f"I could not find a function called `{name}`. Check the spelling "
                "and that it is defined with `def` at the top level of your file."
            )
        obj = self.ns[name]
        if not callable(obj):
            raise CheckFailed(
                f"`{name}` exists but is a {type_name(obj)}, not a function. "
                f"Did a variable called `{name}` replace your function?"
            )
        return obj

    # ---- calling -----------------------------------------------------------
    def call(self, name: str, *args, **kwargs) -> Any:
        """Call the player's function with defensive copies of the arguments."""
        f = self.fn(name)
        label = _call_text(name, args, kwargs)
        try:
            return f(*copy.deepcopy(args), **copy.deepcopy(kwargs))
        except CheckFailed:
            raise
        except RecursionError:
            raise CheckFailed(
                f"`{label}` recursed too deeply. Does every path reach a base case?", raised="RecursionError"
            ) from None
        except Exception as exc:
            raise CheckFailed(f"`{label}` raised {type_name(exc)}: {exc}", raised=type_name(exc)) from None

    def call_with_output(self, name: str, *args, **kwargs) -> tuple[Any, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = self.call(name, *args, **kwargs)
        return result, buf.getvalue()

    def expect_call(
        self,
        name: str,
        *args,
        returns: Any,
        tol: float = 1e-9,
        rel: float | None = None,
        **kwargs,
    ) -> Any:
        """Call ``name(*args, **kwargs)`` and compare with ``returns``.

        Floats are compared with a tolerance; everything else exactly.
        """
        label = _call_text(name, args, kwargs)
        actual = self.call(name, *args, **kwargs)
        if isinstance(returns, float):
            expect.close(actual, returns, tol=tol, rel=rel, what=label)
        elif isinstance(returns, (list, tuple)) and returns and all(isinstance(v, float) for v in returns):
            expect.seq_close(actual, list(returns), tol=tol, what=label)
        else:
            expect.equal(actual, returns, what=label)
        return actual

    def expect_no_mutation(self, name: str, *args, **kwargs) -> Any:
        """The function must not modify the objects it is given."""
        f = self.fn(name)
        before = copy.deepcopy((args, kwargs))
        label = _call_text(name, args, kwargs)
        try:
            result = f(*args, **kwargs)
        except Exception as exc:
            raise CheckFailed(f"`{label}` raised {type_name(exc)}: {exc}", raised=type_name(exc)) from None
        if (args, kwargs) != before:
            raise CheckFailed(
                f"`{name}` changed the data it was given. Callers do not expect their inputs to be "
                "modified: build and return a new object instead."
            )
        return result

    def seconds(self, name: str, *args, repeat: int = 3, **kwargs) -> float:
        """Best-of-``repeat`` wall time of a call, in seconds."""
        f = self.fn(name)
        best = float("inf")
        for _ in range(repeat):
            a, k = copy.deepcopy(args), copy.deepcopy(kwargs)
            start = time.perf_counter()
            f(*a, **k)
            best = min(best, time.perf_counter() - start)
        return best

    # ---- static analysis -----------------------------------------------------
    @property
    def tree(self) -> ast.AST:
        if self._tree is None:
            self._tree = ast.parse(self.source)
        return self._tree

    def function_node(self, name: str) -> ast.FunctionDef | None:
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
                return node  # type: ignore[return-value]
        return None

    def _scope(self, within: str | None) -> ast.AST:
        if within is None:
            return self.tree
        node = self.function_node(within)
        if node is None:
            raise CheckFailed(f"I could not find a function called `{within}` in your code.")
        return node

    def uses_node(self, *node_types: type, within: str | None = None) -> bool:
        return any(isinstance(n, node_types) for n in ast.walk(self._scope(within)))

    def uses_loop(self, within: str | None = None) -> bool:
        return self.uses_node(ast.For, ast.While, within=within)

    def uses_comprehension(self, within: str | None = None) -> bool:
        return self.uses_node(ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp, within=within)

    def uses_call(self, func_name: str, within: str | None = None) -> bool:
        """True if the code calls ``func_name(...)`` or ``something.func_name(...)``."""
        for node in ast.walk(self._scope(within)):
            if isinstance(node, ast.Call):
                target = node.func
                if isinstance(target, ast.Name) and target.id == func_name:
                    return True
                if isinstance(target, ast.Attribute) and target.attr == func_name:
                    return True
        return False

    def imports(self, module: str) -> bool:
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Import) and any(a.name.split(".")[0] == module for a in node.names):
                return True
            if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == module:
                return True
        return False

    def has_docstring(self, name: str) -> bool:
        node = self.function_node(name)
        return bool(node and ast.get_docstring(node))
