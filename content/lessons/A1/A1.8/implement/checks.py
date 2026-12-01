import importlib
from pathlib import Path

from qcheck import CheckFailed, check, expect

FILE_NAME = (
    "The part in brackets is the file name alone, without its folders: the last piece of "
    "`module.__file__`, which `Path(...).name` gives you. The names come from `dir(module)`, leaving out "
    "any that start with an underscore, joined by a comma and a space."
)
COPY = (
    "The point of a package is one definition that everyone imports. Bring the function in with an "
    "`import` statement at the top of your file and call it; do not write the formula or the format "
    "specification again."
)


class Spy:
    """Count calls to a package function, however the player imported it."""

    def __init__(self, s, module_name, name):
        self.module = importlib.import_module(module_name)
        self.name = name
        self.original = getattr(self.module, name)
        self.ns = s.ns
        self.aliases = [key for key, value in s.ns.items() if value is self.original]
        self.calls = 0

    def __enter__(self):
        def counting(*args, **kwargs):
            self.calls += 1
            return self.original(*args, **kwargs)

        setattr(self.module, self.name, counting)
        for key in self.aliases:
            self.ns[key] = counting
        return self

    def __exit__(self, *exc):
        setattr(self.module, self.name, self.original)
        for key in self.aliases:
            self.ns[key] = self.original
        return False


def describe(s, module, label):
    """Call describe_module with a module object (modules cannot be copied, so not through s.call)."""
    function = s.fn("describe_module")
    try:
        result = function(module)
    except Exception as exc:
        raise CheckFailed(
            f"`describe_module({label})` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None
    if result is None:
        raise CheckFailed(f"`describe_module({label})` returned None. It must return the line as a string.")
    expect.is_type(result, str, what=f"describe_module({label})")
    return result


@check("performance_line gives the client's name and total return", concept="py.modules")
def line_basic(s):
    s.expect_call(
        "performance_line", "Okafor Family Trust", 100.0, 104.0, 3.0, returns="Okafor Family Trust: 7.00%"
    )


@check("income defaults to zero, and a loss is negative", category="edge", concept="py.functions")
def line_default_income(s):
    s.expect_call("performance_line", "Lindqvist Estate", 250.0, 240.0, returns="Lindqvist Estate: -4.00%")


@check(
    "The return is calculated by vh.returns.total_return, not by a copy of it",
    concept="py.modules",
    feedback=COPY,
)
def uses_total_return(s):
    with Spy(s, "vh.returns", "total_return") as spy:
        s.call("performance_line", "Okafor Family Trust", 100.0, 104.0, 3.0)
    expect.true(
        spy.calls >= 1,
        "`performance_line` produced its answer without calling `total_return` from `vh.returns`.",
    )


@check(
    "The percentage text is produced by vh.formatting.as_percent",
    concept="py.packages",
    feedback=COPY,
)
def uses_as_percent(s):
    with Spy(s, "vh.formatting", "as_percent") as spy:
        s.call("performance_line", "Okafor Family Trust", 100.0, 104.0, 3.0)
    expect.true(
        spy.calls >= 1,
        "`performance_line` produced its text without calling `as_percent` from `vh.formatting`.",
    )


@check(
    "Your file imports from the package and does not redefine its functions",
    category="quality",
    concept="py.modules",
    feedback=COPY,
)
def imports_not_copies(s):
    expect.true(
        s.imports("vh"),
        "I could not find an import of `vh` in your file. Start with `from vh.returns import total_return`.",
    )
    for name in ("total_return", "simple_return", "as_percent"):
        expect.true(
            s.function_node(name) is None,
            f"Your file defines its own `{name}`. That is the copy this lesson exists to remove: "
            "import the firm's instead.",
        )


@check(
    "describe_module(vh.returns) names the module, its file and what it defines",
    concept="py.modules",
    feedback=FILE_NAME,
)
def describe_returns(s):
    import vh.returns

    expect.equal(
        describe(s, vh.returns, "vh.returns"),
        "vh.returns (returns.py): annualise, chain_returns, simple_return, total_return",
        what="describe_module(vh.returns)",
    )


@check("describe_module works for any module, not only vh.returns", concept="py.packages", feedback=FILE_NAME)
def describe_formatting(s):
    import vh.formatting

    expect.equal(
        describe(s, vh.formatting, "vh.formatting"),
        "vh.formatting (formatting.py): as_money, as_percent",
        what="describe_module(vh.formatting)",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.modules",
    feedback="A hidden case describes a module that is not inside a package and that defines a constant "
    "and some names beginning with an underscore. Every name in `dir(module)` without a leading "
    "underscore is public, whatever kind of thing it is; names with one are private and are left out. "
    "The file name is the last part of `module.__file__`, wherever the file lives.",
)
def describe_other_module(s):
    Path("desk_notes.py").write_text(
        '"""Dev\'s desk notes."""\n\n'
        "BASE_CURRENCY = 'USD'\n"
        "_DRAFT = True\n\n\n"
        "def _helper():\n    return 1\n\n\n"
        "def settle_days(market):\n    return 2\n",
        encoding="utf-8",
    )
    importlib.invalidate_caches()
    module = importlib.import_module("desk_notes")
    expect.equal(
        describe(s, module, "module"),
        "desk_notes (desk_notes.py): BASE_CURRENCY, settle_days",
        what="describe_module(module)",
    )


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="py.functions",
    feedback="A hidden case uses other clients, seven-figure values, income, and a loss. Pass all three "
    "numbers through to the package's `total_return` and let `as_percent` do the rounding: do not "
    "round, scale or format the return yourself.",
)
def line_hidden(s):
    s.expect_call(
        "performance_line",
        "Marchetti Family Office",
        1_250_000.0,
        1_296_875.0,
        45_000.0,
        returns="Marchetti Family Office: 7.35%",
    )
    s.expect_call(
        "performance_line", "Hartwell Family Office", 8_000_000.0, 7_340_000.0, 60_000.0,
        returns="Hartwell Family Office: -7.50%",
    )
    s.expect_call("performance_line", "Lindqvist Estate", 640.0, 640.0, returns="Lindqvist Estate: 0.00%")
