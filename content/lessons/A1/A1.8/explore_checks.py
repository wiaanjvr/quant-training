import types
from importlib import metadata

from qcheck import check, expect


@check("the missing module's error was caught and kept")
def e1(s):
    missing = s.var("missing")
    expect.true(
        isinstance(missing, str) and "No module named" in missing,
        "`missing` should be the text of the ModuleNotFoundError: `str(error)` inside the except block",
    )


@check("a module written to the workspace was imported")
def e2(s):
    module = s.var("house_rules")
    expect.true(
        isinstance(module, types.ModuleType),
        "`house_rules` should be the module you get from `import house_rules`",
    )
    expect.true(
        hasattr(module, "BASE_CURRENCY"),
        "the file house_rules.py should assign BASE_CURRENCY at its top level",
    )


@check("the installed version of NumPy was read from the environment")
def e3(s):
    expect.equal(s.var("numpy_version"), metadata.version("numpy"), what="numpy_version")
