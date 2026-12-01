from importlib import metadata

from qcheck import check, expect


def pin(name):
    return f"{name}=={metadata.version(name)}"


@check("Third-party packages are pinned to the version installed here", concept="py.pip")
def pins_third_party(s):
    s.expect_call("install_list", ["csv", "json", "numpy", "pandas"], returns=[pin("numpy"), pin("pandas")])


@check(
    "Standard-library modules need no line",
    category="edge",
    concept="py.modules",
    feedback="`csv`, `json`, `pathlib` and the rest arrive with Python itself, so there is nothing to "
    "install and nothing to pin. `sys.stdlib_module_names` tells you which names those are.",
)
def stdlib_only(s):
    s.expect_call("install_list", ["csv", "json", "pathlib", "math", "sys"], returns=[])
    s.expect_call("install_list", [], returns=[])


@check(
    "Dotted names and repeats give one line per package",
    concept="py.modules",
    feedback="`scipy.stats` and `scipy.optimize` are two modules inside one installed package, `scipy`. "
    "Only the part before the first dot is what gets installed, and each package is listed once.",
)
def dotted_and_repeated(s):
    modules = ["scipy.stats", "os.path", "numpy", "numpy.linalg", "scipy.optimize", "numpy"]
    s.expect_call("install_list", modules, returns=[pin("numpy"), pin("scipy")])


@check("The lines are sorted by name and the list passed in is unchanged", category="quality", concept="py.pip")
def sorted_and_pure(s):
    modules = ["scipy", "pandas", "json", "matplotlib.pyplot", "numpy"]
    result = s.expect_no_mutation("install_list", modules)
    expect.equal(result, [pin("matplotlib"), pin("numpy"), pin("pandas"), pin("scipy")], what="install_list(modules)")


@check(
    "A package that is not installed here raises ValueError and is named",
    category="edge",
    concept="py.pip",
    feedback="A pin records a version that is known to work. For a package that is not on this machine "
    "there is no such version, so refuse loudly instead of leaving the line out or inventing one. "
    "`importlib.metadata.version` raises `PackageNotFoundError` in that case: catch it and raise a "
    "ValueError that names the package.",
)
def not_installed(s):
    error = expect.raises(ValueError, s.fn("install_list"), ["numpy", "vh_custody.feeds", "csv"])
    expect.true(
        "vh_custody" in str(error),
        f"The ValueError should name the package that could not be pinned (`vh_custody`); its message was: {str(error)!r}",
    )
