import contextlib
import copy
import importlib
import io
import sys
from pathlib import Path

from qcheck import CheckFailed, check, expect

SIBLING = (
    "Inside a package, a module reaches its neighbours by their full name: "
    "`from vh.returns import simple_return`. Call the firm's function; do not write its formula again."
)
SIDE_EFFECTS = (
    "Every statement at the top level of a module runs when the module is imported. A colleague who "
    "writes `from vh.risk import max_drawdown` wants the function, not your test output. Keep `def`s, "
    "imports and constants at the top level, and move everything that prints under "
    '`if __name__ == "__main__":`.'
)

_loaded = {}


def load(s):
    """Save the player's file into the package as vh/risk.py and import it, once."""
    if "module" not in _loaded:
        Path("vh/risk.py").write_text(s.source, encoding="utf-8")
        importlib.invalidate_caches()
        sys.modules.pop("vh.risk", None)
        printed = io.StringIO()
        try:
            with contextlib.redirect_stdout(printed):
                _loaded["module"] = importlib.import_module("vh.risk")
        except Exception as exc:
            _loaded["error"] = f"{type(exc).__name__}: {exc}"
            _loaded["module"] = None
        _loaded["printed"] = printed.getvalue()
    if _loaded["module"] is None:
        raise CheckFailed(
            f"`import vh.risk` failed with {_loaded['error']}. Your file must import cleanly before "
            "anything in it can be used."
        )
    return _loaded["module"]


def via(s, name, *args):
    """Call a function through the imported module, as a colleague would."""
    module = load(s)
    label = f"vh.risk.{name}({', '.join(repr(a) for a in args)})"
    if not hasattr(module, name):
        raise CheckFailed(f"The module `vh.risk` has no function called `{name}`.")
    try:
        return getattr(module, name)(*copy.deepcopy(args)), label
    except Exception as exc:
        raise CheckFailed(f"`{label}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


@check("Your file imports cleanly as vh.risk and knows its own name", concept="py.packages")
def imports_as_module(s):
    module = load(s)
    expect.equal(module.__name__, "vh.risk", what="vh.risk.__name__")
    for name in ("period_returns", "max_drawdown", "risk_line"):
        expect.true(hasattr(module, name), f"After `import vh.risk`, the module has no `{name}`.")


@check(
    "Importing the module prints nothing",
    category="quality",
    concept="py.scope",
    feedback=SIDE_EFFECTS,
)
def import_is_silent(s):
    load(s)
    printed = _loaded["printed"].strip()
    expect.true(
        printed == "",
        f"`import vh.risk` printed {len(printed.splitlines())} line(s), starting with: "
        f"{printed.splitlines()[0][:70] if printed else ''!r}",
    )


@check(
    "Run directly, the file demonstrates risk_line on the sample prices",
    concept="py.modules",
    feedback="The same file behaves in two ways. Imported, its `__name__` is 'vh.risk' and the guarded "
    "block is skipped. Run directly, its `__name__` is '__main__' and the block runs. Put a "
    "`print(risk_line(\"Sample\", [100.0, 120.0, 90.0, 110.0, 80.0]))` under the guard.",
)
def runs_as_script(s):
    expect.true(
        "Sample: max drawdown -33.33%" in s.stdout,
        "When the file is run directly it should print `Sample: max drawdown -33.33%` from inside the "
        f"`__main__` guard. It printed: {s.stdout.strip()[:120]!r}",
    )
    load(s)
    expect.true(
        "Sample: max drawdown" not in _loaded["printed"],
        "The demonstration line was also printed when the file was imported. It belongs under the guard.",
    )


@check("The module starts with a docstring", category="quality", concept="py.packages")
def has_module_docstring(s):
    module = load(s)
    expect.true(
        bool(module.__doc__ and module.__doc__.strip()),
        "`vh.risk.__doc__` is empty. Make the first line of the file a string that says what the module "
        "is for and what units its figures are in.",
    )


@check("period_returns gives the return between each pair of consecutive prices", concept="py.functions")
def returns_basic(s):
    result, label = via(s, "period_returns", [100.0, 110.0, 99.0, 99.0])
    expect.seq_close(result, [0.10, -0.10, 0.0], what=label)


@check(
    "period_returns calls the firm's simple_return for every pair",
    concept="py.modules",
    feedback=SIBLING,
)
def returns_use_package(s):
    module = load(s)
    returns_module = importlib.import_module("vh.returns")
    original = returns_module.simple_return
    aliases = [key for key, value in vars(module).items() if value is original]
    calls = []

    def counting(start_value, end_value):
        calls.append((start_value, end_value))
        return original(start_value, end_value)

    returns_module.simple_return = counting
    for key in aliases:
        setattr(module, key, counting)
    try:
        module.period_returns([50.0, 55.0, 44.0, 66.0])
    except Exception as exc:
        raise CheckFailed(f"`vh.risk.period_returns([50.0, 55.0, 44.0, 66.0])` raised {type(exc).__name__}: {exc}") from None
    finally:
        returns_module.simple_return = original
        for key in aliases:
            setattr(module, key, original)
    expect.true(
        len(calls) >= 3,
        f"For four prices `period_returns` should call `vh.returns.simple_return` three times, once for "
        f"each consecutive pair; it called it {len(calls)} time(s).",
    )


@check("Fewer than two prices give no returns", category="edge", concept="py.functions")
def returns_short(s):
    result, label = via(s, "period_returns", [84.2])
    expect.equal(result, [], what=label)
    result, label = via(s, "period_returns", [])
    expect.equal(result, [], what=label)


@check(
    "max_drawdown is the worst fall from a running peak",
    concept="py.functions",
    feedback="Drawdown is measured from the highest price reached so far, not from the previous price. "
    "Carry a running peak through the loop and keep the lowest value of price / peak - 1.",
)
def drawdown_basic(s):
    result, label = via(s, "max_drawdown", [100.0, 120.0, 90.0, 110.0, 80.0])
    expect.close(result, 80.0 / 120.0 - 1, what=label)
    result, label = via(s, "max_drawdown", [50.0, 52.0, 57.5, 61.0])
    expect.close(result, 0.0, what=label)


@check(
    "risk_line formats the drawdown with the firm's as_percent",
    concept="py.packages",
    feedback="The line is the label, then `: max drawdown `, then the percentage exactly as `as_percent` "
    "from `vh.formatting` produces it with its default two places.",
)
def line_format(s):
    result, label = via(s, "risk_line", "Okafor Family Trust", [200.0, 250.0, 181.25, 240.0])
    expect.equal(result, "Okafor Family Trust: max drawdown -27.50%", what=label)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.scope",
    feedback="A hidden case passes prices as a tuple, a single price, and a series that only rises, and "
    "then checks that the list it handed over is unchanged. A function in a shared module must work from "
    "its arguments alone and leave them as it found them.",
)
def hidden_inputs(s):
    module = load(s)
    prices = [310.0, 295.0, 320.0, 240.0, 260.0]
    before = list(prices)
    try:
        worst = module.max_drawdown(prices)
        returns = module.period_returns(prices)
        line = module.risk_line("Hartwell Family Office", prices)
    except Exception as exc:
        raise CheckFailed("raised", raised=type(exc).__name__) from None
    expect.true(prices == before, "prices changed")
    expect.close(worst, -0.25, what="max_drawdown")
    expect.seq_close(returns, [295 / 310 - 1, 320 / 295 - 1, -0.25, 260 / 240 - 1], what="period_returns")
    expect.equal(line, "Hartwell Family Office: max drawdown -25.00%", what="risk_line")
    result, _ = via(s, "max_drawdown", (40.0, 50.0, 30.0))
    expect.close(result, -0.4, what="max_drawdown")
    result, _ = via(s, "period_returns", (40.0, 50.0, 30.0))
    expect.seq_close(result, [0.25, -0.4], what="period_returns")
    result, _ = via(s, "max_drawdown", [75.0])
    expect.close(result, 0.0, what="max_drawdown")
    result, _ = via(s, "risk_line", "Lindqvist Estate", [10.0, 11.0, 12.5])
    expect.equal(result, "Lindqvist Estate: max drawdown 0.00%", what="risk_line")
