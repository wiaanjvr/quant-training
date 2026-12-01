import sys
from importlib import metadata
from pathlib import Path

from qcheck import CheckFailed, check, expect

PINNED = (
    "A requirement is acceptable only when it names one exact version: `name==version`. Anything looser "
    "lets a different machine install a different version, which is the fault this file exists to "
    "prevent. Refuse it loudly, with a ValueError that quotes the line."
)


def write(name, text):
    Path(name).write_text(text, encoding="utf-8")
    return name


def installed(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        raise CheckFailed(f"The workstation itself has no {name}; this check cannot run.") from None


@check("parse_requirements reads the firm's requirements.txt", concept="py.pip")
def parse_real_file(s):
    s.expect_call(
        "parse_requirements",
        "requirements.txt",
        returns={"vh-analytics": "1.4.2", "numpy": "1.26.4", "pandas": "2.1.4", "vh-marketdata": "0.9.0"},
    )


@check(
    "Comments, blank lines, stray spaces and capital letters do not change the result",
    category="edge",
    concept="py.files",
    feedback="Remove the comment (everything from `#`), strip what is left, and skip the line if nothing "
    "remains. Names are compared in lower case; spaces around the name and the version are not part of "
    "either.",
)
def parse_untidy(s):
    path = write(
        "untidy_requirements.txt",
        "\n# analytics stack\n   SciPy==1.15.3   \n\nMatplotlib  ==  3.10.9   # charts\n   # indented comment\n",
    )
    s.expect_call("parse_requirements", path, returns={"scipy": "1.15.3", "matplotlib": "3.10.9"})


@check("A requirement that is not pinned raises ValueError and quotes the line", concept="py.pip", feedback=PINNED)
def parse_unpinned(s):
    path = write("loose_requirements.txt", "numpy==2.2.6\npandas>=2.0\n")
    error = expect.raises(ValueError, s.fn("parse_requirements"), path)
    expect.true(
        "pandas>=2.0" in str(error),
        f"The ValueError should quote the offending line `pandas>=2.0`; its message was: {str(error)!r}",
    )


@check(
    "A requirements file that does not exist is not hidden",
    category="edge",
    concept="py.files",
    feedback="A missing requirements file is not an empty one. Let the FileNotFoundError reach the "
    "caller: catching it and returning an empty result would report a broken setup as a healthy one.",
)
def parse_missing_file(s):
    expect.raises(FileNotFoundError, s.fn("parse_requirements"), "no_such_requirements.txt")
    expect.raises(FileNotFoundError, s.fn("check_environment"), "no_such_requirements.txt")


@check(
    "in_virtual_environment reports this workstation's Python correctly",
    concept="py.venv",
    feedback="Ask the interpreter itself. The `sys` module records both the environment in use and the "
    "installation it was created from; inside a virtual environment the two differ.",
)
def venv_here(s):
    result = s.call("in_virtual_environment")
    expect.is_type(result, bool, what="in_virtual_environment()")
    expect.equal(result, sys.prefix != sys.base_prefix, what="in_virtual_environment()")


@check(
    "check_environment reports what is wrong with this environment, in file order",
    concept="py.pip",
    feedback="For each pinned package ask the environment what is installed with "
    "`importlib.metadata.version(name)`. A different version and a missing package are different "
    "problems with different wording; a package at exactly the pinned version is not a problem.",
)
def check_real_file(s):
    expected = [
        f"numpy: requires 1.26.4, found {installed('numpy')}",
        f"pandas: requires 2.1.4, found {installed('pandas')}",
        "vh-marketdata: requires 0.9.0, not installed",
    ]
    s.expect_call("check_environment", "requirements.txt", returns=expected)


@check("A file pinned to exactly what is installed has no problems", category="edge", concept="py.pip")
def check_matching_file(s):
    names = ["numpy", "pandas", "scipy", "vh-analytics"]
    path = write("frozen_requirements.txt", "".join(f"{name}=={installed(name)}\n" for name in names))
    s.expect_call("check_environment", path, returns=[])


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.pip",
    feedback="A hidden case contains lines that are not exact pins in several different ways: a bare "
    "name, a range, a compatible-release marker, a missing version, and the same package pinned twice in "
    "different capitalisation. Each must raise ValueError: a requirement that does not name one exact "
    "version is the fault this file exists to prevent. A file holding only comments is valid and pins "
    "nothing, and a comment may follow a pin without a space.",
)
def parse_hidden(s):
    function = s.fn("parse_requirements")
    for index, bad in enumerate(["scipy", "pandas>=2.0,<3", "numpy~=2.2", "polars==", "==1.0", "numpy==2.2.6\nNumPy==1.26.4"]):
        path = write(f"bad_{index}.txt", f"# pins\npytest==9.0.0\n{bad}\n")
        expect.raises(ValueError, function, path)
    path = write("only_comments.txt", "# nothing pinned yet\n\n   # really\n")
    s.expect_call("parse_requirements", path, returns={})
    path = write("tight_comment.txt", "scipy==1.15.3# no space before the comment\nvh-analytics==1.4.2")
    s.expect_call("parse_requirements", path, returns={"scipy": "1.15.3", "vh-analytics": "1.4.2"})


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.venv",
    feedback="A hidden case runs your function under a Python that is not in a virtual environment. "
    "There, `sys.prefix` and `sys.base_prefix` name the same folder. The answer has to come from "
    "comparing those two values when the function is called: not from a fixed value, and not from a "
    "shell setting such as an activation variable, which a directly launched environment does not have.",
)
def venv_hidden(s):
    function = s.fn("in_virtual_environment")
    saved = (sys.prefix, sys.base_prefix)
    try:
        sys.base_prefix = sys.prefix
        outside = function()
        sys.base_prefix = saved[0] + "-base"
        inside = function()
    except Exception as exc:
        raise CheckFailed("raised", raised=type(exc).__name__) from None
    finally:
        sys.prefix, sys.base_prefix = saved
    expect.true(outside is False, "should be False when the two prefixes are equal")
    expect.true(inside is True, "should be True when they differ")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.modules",
    feedback="A hidden case mixes packages that match, packages at another version and packages that "
    "are not installed, with names in capital letters, and expects one line per problem in the order of "
    "the file and nothing for the packages that match. The installed version must be asked of the "
    "environment each time, never assumed.",
)
def check_hidden(s):
    path = write(
        "mixed_requirements.txt",
        "# mixed\n"
        f"SciPy=={installed('scipy')}\n"
        "vh-custody==2.0.1   # not installed anywhere\n"
        f"Pandas=={installed('pandas')}\n"
        "VH-Analytics==1.4.0\n"
        "matplotlib==0.0.1\n",
    )
    expected = [
        "vh-custody: requires 2.0.1, not installed",
        "vh-analytics: requires 1.4.0, found 1.4.2",
        f"matplotlib: requires 0.0.1, found {installed('matplotlib')}",
    ]
    result, printed = s.call_with_output("check_environment", path)
    expect.equal(result, expected, what="check_environment(path)")
