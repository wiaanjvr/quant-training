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
import os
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
_repr.maxlevel = 3


def _defensive_copy(value: Any) -> Any:
    """A deep copy, so that a check's own data cannot be changed by the player's function. Objects that
    cannot be copied (modules, open files, connections, locks) are passed through as they are."""
    try:
        return copy.deepcopy(value)
    except Exception:  # noqa: BLE001
        return value


def _plain(value: Any) -> Any:
    """NumPy scalars as the Python numbers they represent, so that messages read `0.1`, not `np.float64(0.1)`."""
    item = getattr(value, "item", None)
    if item is not None and type(value).__module__ == "numpy" and getattr(value, "shape", None) == ():
        try:
            return item()
        except Exception:  # noqa: BLE001
            return value
    return value


def short(value: Any) -> str:
    """A compact, learner-friendly repr, including for NumPy and pandas objects."""
    value = _plain(value)
    module = type(value).__module__.split(".")[0]
    try:
        if module == "numpy" and hasattr(value, "shape"):
            import numpy as np  # noqa: PLC0415

            text = np.array2string(value, threshold=8, edgeitems=3, precision=6, max_line_width=100)
            return f"array{text} (shape {value.shape})" if value.ndim else text
        if module == "pandas":
            kind = type(value).__name__
            if kind == "DataFrame":
                columns = ", ".join(str(c) for c in list(value.columns)[:6])
                more = ", ..." if value.shape[1] > 6 else ""
                return f"DataFrame of {value.shape[0]} rows x {value.shape[1]} columns ({columns}{more})"
            if kind == "Series":
                head = ", ".join(f"{k}: {_repr.repr(_plain(v))}" for k, v in list(value.items())[:4])
                more = ", ..." if len(value) > 4 else ""
                return f"Series of {len(value)} ({head}{more})"
        return _repr.repr(value)
    except Exception:  # pragma: no cover - exotic objects
        return f"<{type(value).__name__}>"


def same(a: Any, b: Any) -> bool:
    """Equality that also works for NumPy arrays and pandas objects (NaN equals NaN), recursively."""
    a, b = _plain(a), _plain(b)
    module_a = type(a).__module__.split(".")[0]
    module_b = type(b).__module__.split(".")[0]
    if "pandas" in (module_a, module_b) and hasattr(a, "equals") and hasattr(b, "equals"):
        # Series, DataFrame and Index; scalars such as Timestamp fall through to ordinary equality
        try:
            return type(a) is type(b) and bool(a.equals(b))
        except Exception:  # noqa: BLE001
            return False
    if "numpy" in (module_a, module_b):
        import numpy as np  # noqa: PLC0415

        try:
            left, right = np.asarray(a), np.asarray(b)
            if left.shape != right.shape:
                return False
            try:
                return bool(np.array_equal(left, right, equal_nan=True))
            except TypeError:
                return bool(np.array_equal(left, right))
        except Exception:  # noqa: BLE001
            return False
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return type(a) is type(b) and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    try:
        if a is b:
            return True
        if isinstance(a, float) and isinstance(b, float) and a != a and b != b:
            return True  # NaN equals NaN, as in the array comparison above
        return bool(a == b)
    except Exception:  # noqa: BLE001
        return False


def chart_title(ax: Any) -> str:
    """The title of a matplotlib Axes wherever it sits. The house style places titles on the left, so
    `ax.get_title()` (the centre title) is empty for a title the player set with `set_title`."""
    for loc in ("center", "left", "right"):
        text = ax.get_title(loc=loc)
        if text:
            return text
    return ""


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


def _text_difference(actual: str, expected: str, what: str) -> str:
    """Two strings that differ: short ones in full, long ones around the first character that differs."""
    if len(actual) <= 70 and len(expected) <= 70:
        return f"`{what}` should give {expected!r}, but it gave {actual!r}."
    at = next((i for i, (a, b) in enumerate(zip(actual, expected)) if a != b), min(len(actual), len(expected)))
    start = max(0, at - 25)

    def window(text: str) -> str:
        piece = text[start:at + 25]
        return ("..." if start else "") + repr(piece) + ("..." if at + 25 < len(text) else "")

    return (
        f"`{what}` differs from what was expected at character {at + 1}"
        f" (expected {len(expected)} characters, got {len(actual)}).\n"
        f"Expected: {window(expected)}\nGot:      {window(actual)}"
    )


def _is_random_source(value: Any) -> bool:
    """A NumPy random generator (Generator, RandomState or a bit generator), whose state changes as it is used."""
    return type(value).__module__.startswith("numpy.random") or type(value).__name__ in {"Generator", "RandomState"}


def _is_number(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


# The numerical tolerance policy (docs/content-authoring.md, "Numbers"). A check compares what the
# mathematics fixes, never how a number is presented, and allows only the error a correct method makes.
TOLERANCES: dict[str, dict[str, float]] = {
    "closed_form": dict(tol=1e-12, rel=1e-9),  # a formula evaluated directly: only floating-point error
    "numerical": dict(tol=1e-9, rel=1e-6),  # root-finding, numerical derivatives and integrals, optimisers
    "money": dict(tol=0.005, rel=0.0),  # amounts that are reported to the cent (or the hundredth of a million)
    "rate": dict(tol=5e-7, rel=0.0),  # yields and returns as decimals, to a hundredth of a basis point
}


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
        actual, expected = _plain(actual), _plain(expected)
        if type(actual) is not type(expected) and not (_is_number(actual) and _is_number(expected)):
            if same(actual, expected):
                return
            raise CheckFailed(
                f"`{what}` should give {short(expected)} ({type_name(expected)}), "
                f"but it gave {short(actual)} ({type_name(actual)})."
            )
        if not same(actual, expected):
            if isinstance(actual, str) and isinstance(expected, str):
                raise CheckFailed(_text_difference(actual, expected, what))
            raise CheckFailed(f"`{what}` should give {short(expected)}, but it gave {short(actual)}.")

    def close(
        self,
        actual: Any,
        expected: float,
        tol: float | None = None,
        rel: float | None = None,
        what: str = "the result",
        kind: str | None = None,
    ) -> None:
        """Within ``tol`` (absolute) or ``rel`` (relative), whichever is larger. ``kind`` names a policy
        tolerance from TOLERANCES; an explicit ``tol`` or ``rel`` overrides that part of it."""
        if kind is not None:
            if kind not in TOLERANCES:
                raise ValueError(f"unknown tolerance kind {kind!r}; use one of {sorted(TOLERANCES)}")
            tol = TOLERANCES[kind]["tol"] if tol is None else tol
            rel = (TOLERANCES[kind]["rel"] or None) if rel is None else rel
        tol = 1e-9 if tol is None else tol
        expected = _plain(expected)  # messages read 0.25, not np.float64(0.25)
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
            raise CheckFailed(f"`{what}` should give {expected!r}, but it gave {_plain(actual)!r}.")

    def estimate(self, actual: Any, truth: float, se: float, z: float = 4.0, what: str = "the estimate") -> None:
        """A Monte Carlo (or any sampled) estimate: within ``z`` standard errors of the true value.

        ``se`` is the standard error of a correct estimate with the player's sample size. At z = 4 a correct
        simulation fails about once in 16,000 runs, so a failure is evidence of a mistake, not bad luck."""
        self.close(actual, truth, tol=float("inf"), what=what)  # type and NaN checks only
        value = float(actual)
        distance = abs(value - truth) / se if se > 0 else float("inf")
        if distance > z:
            raise CheckFailed(
                f"`{what}` gave {value:.6g}, which is {distance:.1f} standard errors from the true value "
                f"{truth:.6g} (one standard error is {se:.3g} at this sample size). Sampling error alone almost "
                f"never moves a correct estimate more than {z:g} standard errors, so something in the method "
                "differs from what was asked."
            )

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
class ResultSet:
    """Rows returned by a SQL query."""

    columns: list[str]
    rows: list[tuple]
    truncated: bool = False  # the query returned more rows than the harness keeps

    def column(self, name: str) -> list:
        lowered = [c.lower() for c in self.columns]
        if name.lower() not in lowered:
            raise CheckFailed(f"Your result has no column called `{name}`. Its columns are: {', '.join(self.columns)}.")
        index = lowered.index(name.lower())
        return [row[index] for row in self.rows]

    def __len__(self) -> int:
        return len(self.rows)


def _normalise_row(row, tol: float) -> tuple:
    digits = max(0, round(-math.log10(tol))) if tol > 0 else 9
    return tuple(round(v, digits) if isinstance(v, float) else v for v in row)


@dataclass
class Submission:
    """Everything a check can inspect about one submission."""

    ns: dict
    source: str
    stdout: str = ""
    _tree: ast.AST | None = field(default=None, repr=False)
    # SQL challenges only
    result: ResultSet | None = None  # rows returned by the player's last query
    db: Any = None  # sqlite3 connection, in the state the player's statements left it
    statements: list[str] = field(default_factory=list)
    reference_path: str | None = None  # an untouched copy of the database
    database_path: str | None = None  # the database the player's statements ran against
    # When the checks run after the player's code failed (Explore experiments that provoke an error):
    # {"type": "ZeroDivisionError", "message": ..., "line": ...}, otherwise None.
    error: dict | None = None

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
            return f(*[_defensive_copy(a) for a in args], **{k: _defensive_copy(v) for k, v in kwargs.items()})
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
        # A random generator is meant to advance when drawn from: that is using it, not mutating data.
        keep = [i for i, a in enumerate(args) if not _is_random_source(a)]
        keys = [k for k, v in kwargs.items() if not _is_random_source(v)]
        changed_args = not same([args[i] for i in keep], [before[0][i] for i in keep])
        changed_kwargs = not same({k: kwargs[k] for k in keys}, {k: before[1][k] for k in keys})
        if changed_args or changed_kwargs:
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
            a = [_defensive_copy(x) for x in args]
            k = {key: _defensive_copy(v) for key, v in kwargs.items()}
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

    # ---- randomness -------------------------------------------------------------------
    # The house convention: a function that draws random numbers takes ``rng``, a numpy Generator made by
    # ``np.random.default_rng(seed)``, and draws only from it. Results are then reproducible and testable.
    GLOBAL_RANDOM = {
        "seed", "rand", "randn", "randint", "random", "random_sample", "choice", "normal", "uniform",
        "standard_normal", "standard_t", "multivariate_normal", "permutation", "shuffle", "binomial",
        "poisson", "exponential", "lognormal", "integers",
    }

    def uses_global_random(self, within: str | None = None) -> bool:
        """True if the code draws from hidden global state (``np.random.normal``, ``random.random`` ...)
        rather than from a Generator it was given."""
        imported_random = self.imports("random")
        for node in ast.walk(self._scope(within)):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            owner = node.func.value
            # np.random.<draw>(...) or numpy.random.<draw>(...)
            if (
                isinstance(owner, ast.Attribute)
                and owner.attr == "random"
                and isinstance(owner.value, ast.Name)
                and owner.value.id in ("np", "numpy")
                and node.func.attr in self.GLOBAL_RANDOM
            ):
                return True
            if imported_random and isinstance(owner, ast.Name) and owner.id == "random":
                return True
            # scipy.stats: dist.rvs(...) with no random_state draws from numpy's global generator
            if node.func.attr == "rvs" and not any(k.arg == "random_state" for k in node.keywords):
                return True
        return False

    def expect_reproducible(self, name: str, *args, seeds: tuple[int, int] = (20260214, 7), **kwargs) -> Any:
        """Calling ``name(..., rng=default_rng(seed))`` twice with one seed gives the same result, and a
        different seed gives a different one. Returns the first result."""
        import numpy as np

        label = _call_text(name, args, {**kwargs, "rng": "np.random.default_rng(seed)"})
        first = self.call(name, *args, rng=np.random.default_rng(seeds[0]), **kwargs)
        again = self.call(name, *args, rng=np.random.default_rng(seeds[0]), **kwargs)
        if not same(first, again):
            raise CheckFailed(
                f"`{label}` gave different results for the same seed ({short(first)} then {short(again)}). "
                "Every random draw should come from the `rng` argument, so that a seed reproduces a result exactly."
            )
        other = self.call(name, *args, rng=np.random.default_rng(seeds[1]), **kwargs)
        if same(first, other):
            raise CheckFailed(
                f"`{label}` gave the same result for two different seeds. The function does not seem to draw "
                "anything from the `rng` it was given."
            )
        return first

    # ---- structured findings -------------------------------------------------------
    def findings(self, fields: dict[str, Any], variable: str = "FINDINGS", min_words: int = 12) -> dict:
        """The player's structured findings: a dict named ``variable`` with exactly the given fields.

        A field's kind is ``"number"``, ``"bool"``, ``"text"`` (at least ``min_words`` words) or a tuple of
        the allowed strings. Returns the dict once its shape is right; checks then judge the content."""
        if not self.has(variable):
            raise CheckFailed(
                f"There is no `{variable}`. The brief asks for your findings as a dictionary named `{variable}` "
                f"with the keys {', '.join(repr(k) for k in fields)}."
            )
        found = self.var(variable)
        if not isinstance(found, dict):
            raise CheckFailed(f"`{variable}` should be a dict, but it is {short(found)} ({type_name(found)}).")
        missing = [k for k in fields if k not in found]
        if missing:
            raise CheckFailed(f"`{variable}` is missing {', '.join(repr(k) for k in missing)}.")
        extra = [k for k in found if k not in fields]
        if extra:
            raise CheckFailed(f"`{variable}` has keys the brief did not ask for: {', '.join(repr(k) for k in extra)}.")
        for key, kind in fields.items():
            value = found[key]
            if kind == "number":
                if not (_is_number(value) or (type_name(value).startswith(("float", "int")) and not isinstance(value, bool))):
                    raise CheckFailed(f"`{variable}[{key!r}]` should be a number, but it is {short(value)} ({type_name(value)}).")
                if math.isnan(float(value)):
                    raise CheckFailed(f"`{variable}[{key!r}]` is nan. Report the number your analysis produced.")
            elif kind == "bool":
                if type_name(value) not in ("bool", "bool_"):
                    raise CheckFailed(f"`{variable}[{key!r}]` should be True or False, but it is {short(value)}.")
            elif kind == "text":
                if not isinstance(value, str) or len(value.split()) < min_words:
                    raise CheckFailed(
                        f"`{variable}[{key!r}]` should be a sentence or two in your own words (at least {min_words} "
                        f"words), but it is {short(value)}."
                    )
            elif isinstance(kind, tuple):
                if value not in kind:
                    raise CheckFailed(f"`{variable}[{key!r}]` should be one of {', '.join(repr(k) for k in kind)}, but it is {short(value)}.")
            else:
                raise ValueError(f"unknown findings field kind {kind!r}")
        return found

    # ---- tests written by the player -----------------------------------------------
    def tests(self) -> dict[str, Callable]:
        """The player's ``test_*`` functions, in definition order."""
        return {name: obj for name, obj in self.ns.items() if name.startswith("test_") and callable(obj)}

    def run_tests(self, replace: dict[str, Any] | None = None) -> list[tuple[str, bool, str]]:
        """Run every ``test_*`` function. ``replace`` swaps names in the player's module for the
        duration, which is how a check tries their tests against a deliberately faulty implementation."""
        tests = self.tests()
        if not tests:
            raise CheckFailed("I could not find any test functions. A test is a function whose name starts with `test_`.")
        saved = {name: self.ns.get(name) for name in (replace or {})}
        self.ns.update(replace or {})
        outcomes = []
        try:
            for name, test in tests.items():
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        test()
                    outcomes.append((name, True, ""))
                except AssertionError as exc:
                    outcomes.append((name, False, str(exc) or "assertion failed"))
                except BaseException as exc:  # noqa: BLE001
                    # pytest's own outcomes (a `pytest.raises` that did not raise, `pytest.fail`) are
                    # BaseExceptions; they are test failures. The harness's time limit is not.
                    if isinstance(exc, (KeyboardInterrupt, SystemExit)) or type(exc).__name__ == "_Timeout":
                        raise
                    outcomes.append((name, False, f"{type_name(exc)}: {exc}"))
        finally:
            self.ns.update(saved)
        return outcomes

    def expect_tests_pass(self) -> None:
        """Every test must pass against the implementation the player was given."""
        failed = [(name, message) for name, ok, message in self.run_tests() if not ok]
        if failed:
            name, message = failed[0]
            raise CheckFailed(
                f"`{name}` fails against the correct implementation ({message}). A test that fails on correct "
                "code is asserting something that is not true."
            )

    def expect_tests_catch(self, name: str, faulty: Any, fault: str) -> None:
        """At least one test that passes on the correct implementation must fail on the faulty one.
        A test that fails on correct code catches nothing: it would fail whatever the code did."""
        sound = {test for test, ok, _ in self.run_tests() if ok}
        if not sound:
            raise CheckFailed(
                "None of your tests passes against the correct implementation, so none of them can tell a correct "
                "implementation from a faulty one."
            )
        caught = [test for test, ok, _ in self.run_tests({name: faulty}) if test in sound and not ok]
        if not caught:
            raise CheckFailed(f"Your tests all pass against an implementation that {fault}. No test notices.")

    # ---- SQL ------------------------------------------------------------------------
    def query(self, sql: str, params: tuple = (), fresh: bool = False, committed: bool = False) -> ResultSet:
        """Run SQL for the check.

        fresh      on an untouched copy of the database, as it was before the player's script ran
        committed  on the player's database through a second connection, which sees only what the
                   player's statements committed (an open transaction's changes are invisible to it)
        default    on the player's own connection, which also sees its own uncommitted changes
        """
        import sqlite3  # noqa: PLC0415

        if fresh or committed:
            path = self.reference_path if fresh else self.database_path
            if not path:
                raise CheckFailed("This challenge has no database to query.")
            # A short busy timeout: if the player's open transaction holds an exclusive lock, say so at once
            # instead of waiting past the check's own time limit.
            connection = sqlite3.connect(path, isolation_level=None, timeout=0.2)
        else:
            if self.db is None:
                raise CheckFailed("This challenge has no database to query.")
            connection = self.db
        try:
            try:
                cursor = connection.execute(sql, params)
            except sqlite3.OperationalError as exc:
                if committed and "locked" in str(exc):
                    raise CheckFailed(
                        "Your script left an exclusive transaction open, so nothing else can read the database. "
                        "A transaction must end with COMMIT or ROLLBACK."
                    ) from None
                raise
            columns = [d[0] for d in cursor.description] if cursor.description else []
            return ResultSet(columns, [tuple(r) for r in cursor.fetchall()])
        finally:
            if fresh or committed:
                connection.close()

    def rerun(self, changes: str = "", seconds: float = 1.5) -> ResultSet:
        """Run the player's statements again on a fresh copy of the database with ``changes`` applied first,
        and return the rows of their last query. Hidden checks use it to catch answers that were hard-coded
        to today's data: change the data, and a correct query still gives the right answer.
        """
        import shutil  # noqa: PLC0415
        import sqlite3  # noqa: PLC0415
        import tempfile  # noqa: PLC0415

        if not self.reference_path:
            raise CheckFailed("This challenge has no database to query.")
        folder = tempfile.mkdtemp(dir=".")
        path = os.path.join(folder, "rerun.db")
        shutil.copyfile(self.reference_path, path)
        connection = sqlite3.connect(path, isolation_level=None)
        try:
            if changes:
                connection.executescript(changes)
            deadline = time.perf_counter() + seconds
            connection.set_progress_handler(lambda: 1 if time.perf_counter() > deadline else 0, 20_000)
            last: ResultSet | None = None
            for statement in self.statements:
                try:
                    cursor = connection.execute(statement)
                except sqlite3.Error as exc:
                    if "interrupted" in str(exc):
                        raise CheckFailed("On a changed copy of the data, your SQL did not finish in time.") from None
                    raise CheckFailed(f"On a changed copy of the data, your SQL failed: {exc}") from None
                if cursor.description is not None:
                    rows = cursor.fetchmany(250_001)
                    last = ResultSet([d[0] for d in cursor.description], [tuple(r) for r in rows[:250_000]], len(rows) > 250_000)
            if last is None:
                raise CheckFailed("Your SQL did not return any rows to check. The last statement should be a `SELECT`.")
            return last
        finally:
            connection.close()
            shutil.rmtree(folder, ignore_errors=True)

    def expect_rerun(
        self, changes: str, reference_sql: str, *, ordered: bool = False, tol: float = 1e-6, seconds: float = 1.5
    ) -> None:
        """With ``changes`` applied to a fresh copy, the player's query must give what ``reference_sql`` gives.
        Raise ``seconds`` (and the challenge's ``check_s`` limit) for heavy multi-statement scripts."""
        actual = self.rerun(changes, seconds=seconds)
        saved = self.result
        self.result = actual
        try:
            self.expect_result(reference_sql, ordered=ordered, tol=tol, fresh=False, against=changes)
        finally:
            self.result = saved

    @property
    def in_transaction(self) -> bool:
        """True if the player's script opened a transaction (BEGIN) and never committed or rolled it back."""
        return bool(self.db is not None and self.db.in_transaction)

    def expect_result(
        self,
        reference_sql: str | None = None,
        *,
        rows: list[tuple] | None = None,
        columns: list[str] | None = None,
        ordered: bool = False,
        check_names: bool = True,
        tol: float = 1e-6,
        fresh: bool = True,
        against: str | None = None,
    ) -> ResultSet:
        """Compare the player's result set with a reference query (or literal rows).

        ordered      row order is part of the specification (the brief asked for a sort)
        check_names  column names and their order must match (case-insensitive)
        """
        if self.result is None:
            raise CheckFailed("Your SQL did not return any rows to check. The last statement should be a `SELECT`.")
        if self.result.truncated:
            raise CheckFailed(
                f"Your query returned more than {len(self.result.rows):,} rows, which is far more than this question "
                "needs. Check that every JOIN has a condition, that a recursive query has a condition that stops it, "
                "and that the WHERE clause filters what it should."
            )
        if reference_sql is not None and against is not None:
            import shutil  # noqa: PLC0415
            import sqlite3  # noqa: PLC0415
            import tempfile  # noqa: PLC0415

            folder = tempfile.mkdtemp(dir=".")
            path = os.path.join(folder, "expected.db")
            shutil.copyfile(self.reference_path, path)
            connection = sqlite3.connect(path, isolation_level=None)
            try:
                connection.executescript(against)
                cursor = connection.execute(reference_sql)
                expected = ResultSet([d[0] for d in cursor.description], [tuple(r) for r in cursor.fetchall()])
            finally:
                connection.close()
                shutil.rmtree(folder, ignore_errors=True)
        elif reference_sql is not None:
            expected = self.query(reference_sql, fresh=fresh)
        else:
            expected = ResultSet(columns or [], rows or [])
        actual = self.result
        if check_names and expected.columns:
            if [c.lower() for c in actual.columns] != [c.lower() for c in expected.columns]:
                raise CheckFailed(
                    f"Your result has the columns ({', '.join(actual.columns)}); the specification asks for "
                    f"({', '.join(expected.columns)}), in that order."
                )
        elif expected.rows and actual.rows and len(actual.rows[0]) != len(expected.rows[0]):
            raise CheckFailed(
                f"Your result has {len(actual.rows[0])} columns; the specification asks for {len(expected.rows[0])}."
            )
        if len(actual.rows) != len(expected.rows):
            raise CheckFailed(
                f"Your query returned {len(actual.rows)} row{'s' if len(actual.rows) != 1 else ''}; "
                f"the correct result has {len(expected.rows)}."
            )
        got = [_normalise_row(r, tol) for r in actual.rows]
        want = [_normalise_row(r, tol) for r in expected.rows]
        if ordered:
            for index, (a, e) in enumerate(zip(got, want), start=1):
                if a != e:
                    raise CheckFailed(f"Row {index} is {short(a)}; it should be {short(e)}. Row order is part of the specification.")
        else:
            key = lambda row: tuple((v is None, str(type(v).__name__), v if v is not None else 0) for v in row)  # noqa: E731
            try:
                got_sorted, want_sorted = sorted(got, key=key), sorted(want, key=key)
            except TypeError:
                got_sorted, want_sorted = sorted(got, key=repr), sorted(want, key=repr)
            if got_sorted != want_sorted:
                wrong = next((row for row in got if row not in want), None)
                missing = next((row for row in want if row not in got), None)
                detail = f" For example, your row {short(wrong)} is not in the correct result." if wrong is not None else ""
                if missing is not None and wrong is None:
                    detail = f" For example, the row {short(missing)} is missing from yours."
                raise CheckFailed(f"Your query returns the right number of rows, but their contents differ.{detail}")
        return actual

    def plan(self, sql: str | None = None) -> str:
        """SQLite's query plan for the player's last SELECT (or for ``sql``), one step per line."""
        import re  # noqa: PLC0415

        def bare(statement: str) -> str:
            return re.sub(r"--[^\n]*|/\*.*?\*/", " ", statement, flags=re.S).strip()

        text = sql
        if text is None:
            selects = [bare(st) for st in self.statements if bare(st).lower().startswith(("select", "with"))]
            if not selects:
                raise CheckFailed("I could not find a `SELECT` statement to examine.")
            text = selects[-1]
        rows = self.query("EXPLAIN QUERY PLAN " + text.rstrip().rstrip(";"))
        return "\n".join(str(row[-1]) for row in rows.rows)

    def sql_uses(self, *keywords: str) -> bool:
        """True if every keyword appears in the player's SQL, ignoring comments, strings and case."""
        import re  # noqa: PLC0415

        cleaned = re.sub(r"--[^\n]*|/\*.*?\*/|'(?:''|[^'])*'", " ", self.source, flags=re.S).lower()
        return all(re.search(r"\b" + re.escape(k.lower()).replace(r"\ ", r"\s+") + r"\b", cleaned) for k in keywords)
