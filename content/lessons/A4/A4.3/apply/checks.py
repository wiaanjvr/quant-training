import ast
import sys
from pathlib import Path

import pytest
from qcheck import CheckFailed, check, expect

TEST_FILE = "test_fees.py"


# ---- broken copies of vh.fees ----------------------------------------------------------------------------


def rate_card(first=1_000_000, second=5_000_000, inclusive_first=True, inclusive_second=True, refuse_negative=True, flat=False):
    """Build a version of fee_rate. With no arguments it is the rate card in the client agreement."""

    def fee_rate(assets):
        if refuse_negative and assets < 0:
            raise ValueError("assets cannot be negative")
        if flat:
            return 0.0100
        if assets > second or (inclusive_second and assets == second):
            return 0.0050
        if assets > first or (inclusive_first and assets == first):
            return 0.0075
        return 0.0100

    return fee_rate


def bills_accounts_separately(accounts):
    import vh.fees  # noqa: PLC0415

    return sum(vh.fees.annual_fee(value) for value in accounts.values())


def empties_the_dict(accounts):
    import vh.fees  # noqa: PLC0415

    total = 0.0
    while accounts:
        _, value = accounts.popitem()
        total += value
    return vh.fees.annual_fee(total)


# ---- running the player's test file ----------------------------------------------------------------------


class Recorder:
    """A pytest plugin that notes what was collected and how each test ended."""

    def __init__(self):
        self.outcomes = {}
        self.collection_errors = []

    def pytest_collectreport(self, report):
        if report.failed:
            self.collection_errors.append(str(report.longrepr))

    def pytest_runtest_logreport(self, report):
        if report.when == "call" or report.outcome == "failed":
            self.outcomes[report.nodeid] = report.outcome

    @property
    def failed(self):
        return [name for name, outcome in self.outcomes.items() if outcome == "failed"]

    @property
    def passed(self):
        return [name for name, outcome in self.outcomes.items() if outcome == "passed"]


class NotReady(CheckFailed):
    """The player's test file cannot be assessed as it stands."""


WAIT = "Your test file cannot be assessed yet. The first check says why."


def short_name(nodeid):
    return nodeid.split("::", 1)[-1]


def run_suite(replace=None):
    """Run the player's test_fees.py in this process, optionally with functions of vh.fees swapped for faulty ones."""
    if not Path(TEST_FILE).exists():
        raise NotReady(
            "I could not find `test_fees.py` in the workspace. Write the tests there with "
            '`Path("test_fees.py").write_text(...)` before running pytest.'
        )
    import vh.fees as fees  # noqa: PLC0415

    replace = replace or {}
    saved = {name: getattr(fees, name) for name in replace}
    for name, faulty in replace.items():
        setattr(fees, name, faulty)
    # pytest imports a test file once per process: forget it, so that it is imported again and sees the swap
    for name, module in list(sys.modules.items()):
        if Path(getattr(module, "__file__", None) or "").name == TEST_FILE:
            del sys.modules[name]
    recorder = Recorder()
    try:
        code = int(pytest.main(["-q", "-p", "no:cacheprovider", TEST_FILE], plugins=[recorder]))
    finally:
        for name, original in saved.items():
            setattr(fees, name, original)
    return code, recorder


def baseline(require_green=False):
    """The tests that pass on the firm's module. Raises a readable failure if nothing can be run."""
    code, recorder = run_suite()
    if recorder.collection_errors:
        last = recorder.collection_errors[0].strip().splitlines()[-1].lstrip("E ").strip()
        raise NotReady(f"pytest could not import `test_fees.py`: {last}")
    if code == 5 or not recorder.outcomes:
        raise NotReady(
            "pytest collected no tests from `test_fees.py`. Test functions must have names that start "
            "with `test_` and sit at the top level of the file."
        )
    if recorder.failed and require_green:
        raise NotReady(
            f"`{short_name(recorder.failed[0])}` fails against the firm's module. A test that fails on "
            "correct code is asserting something the agreement does not say: check its expected value by hand."
        )
    return set(recorder.passed)


def catches(replace, fault):
    """A fault is caught when a test that passes on the firm's module fails on the broken copy."""
    try:
        reliable = baseline()
    except NotReady:
        raise CheckFailed(WAIT) from None
    _, recorder = run_suite(replace)
    if not [name for name in recorder.failed if name in reliable]:
        raise CheckFailed(f"Every test in `test_fees.py` still passes against a copy of `vh.fees` that {fault}. No test notices.")


def parse_tests():
    try:
        return ast.parse(Path(TEST_FILE).read_text(encoding="utf-8"))
    except SyntaxError as exc:
        raise CheckFailed(f"`test_fees.py` has a syntax error on line {exc.lineno}: {exc.msg}") from None


def is_fixture(function):
    for decorator in function.decorator_list:
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        name = target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", "")
        if name == "fixture":
            return True
    return False


IMPORTED = (
    "The broken copy replaces functions inside the module `vh.fees`. Your tests see it only if they call "
    "the module's functions: `from vh.fees import fee_rate, annual_fee, household_fee` at the top of "
    "`test_fees.py`, not copies of the code pasted into the test file."
)


@check(
    "test_fees.py is written, pytest passes on the firm's module, and exit_code is 0",
    concept="se.pytest",
    feedback="Write the file first, then run it: `exit_code = pytest.main([\"-q\", \"-p\", "
    "\"no:cacheprovider\", \"test_fees.py\"])`. An exit code of 1 means a test failed, and the report "
    "printed above it says which; 5 means pytest found no tests.",
)
def runs_green(s):
    reliable = baseline(require_green=True)
    expect.true(len(reliable) >= 1, "pytest ran no tests.")
    exit_code = s.var("exit_code")
    expect.true(
        isinstance(exit_code, int) and int(exit_code) == 0,
        f"`exit_code` should be 0, the result of a pytest run in which every test passed, but it is {exit_code!r}.",
    )
    source = Path(TEST_FILE).read_text(encoding="utf-8")
    expect.true("vh.fees" in source, "`test_fees.py` should import the functions it tests from `vh.fees`.")


@check(
    "One parametrised test walks at least five rows of the rate card",
    concept="se.fixtures_parametrize",
    feedback="`@pytest.mark.parametrize(\"assets, expected\", [...])` above one test function runs it "
    "once per row. Each row is reported as its own test, with the row's values in square brackets.",
)
def parametrised(s):
    try:
        reliable = baseline()
    except NotReady:
        raise CheckFailed(WAIT) from None
    rows = {}
    for nodeid in reliable:
        name = short_name(nodeid)
        if "[" in name:
            function = name.split("[", 1)[0]
            rows[function] = rows.get(function, 0) + 1
    expect.true(rows, "None of the tests that ran is parametrised.")
    best = max(rows, key=rows.get)
    expect.true(
        rows[best] >= 5,
        f"`{best}` ran {rows[best]} row{'s' if rows[best] != 1 else ''}. The rate card needs at least five: "
        "both boundaries, a value just below each, and a value inside each band.",
    )


@check(
    "At least one test receives a fixture defined in the file",
    concept="se.fixtures_parametrize",
    feedback="Decorate a function with `@pytest.fixture` and have it return the household. A test asks "
    "for it by having a parameter with the fixture's name; pytest calls the fixture and passes in the result.",
)
def uses_fixture(s):
    try:
        reliable = baseline()
    except NotReady:
        raise CheckFailed(WAIT) from None
    functions = [node for node in ast.walk(parse_tests()) if isinstance(node, ast.FunctionDef)]
    fixtures = {function.name for function in functions if is_fixture(function)}
    expect.true(fixtures, "`test_fees.py` defines no fixture.")
    users = [
        function.name
        for function in functions
        if function.name.startswith("test") and fixtures & {argument.arg for argument in function.args.args}
    ]
    expect.true(users, f"No test takes the fixture `{sorted(fixtures)[0]}` as a parameter.")
    ran = {short_name(nodeid).split("[", 1)[0] for nodeid in reliable}
    expect.true(set(users) & ran, f"`{users[0]}` uses a fixture but did not run and pass.")


@check("Your tests notice a flat 1% charged on every portfolio", concept="se.test_design", feedback=IMPORTED)
def catches_flat_fee(s):
    catches({"fee_rate": rate_card(flat=True)}, "charges 1.00% whatever the size of the portfolio")


@check(
    "Your tests notice a portfolio of exactly 1,000,000 charged at 1.00%",
    category="edge",
    concept="se.test_design",
    feedback="Only one value can tell `>=` from `>`: the boundary itself. Include a row for exactly "
    "1,000,000, with the rate the agreement gives it.",
)
def catches_first_boundary(s):
    catches({"fee_rate": rate_card(inclusive_first=False)}, "moves into the 0.75% band only above 1,000,000, not at it")


@check(
    "Your tests notice a portfolio of exactly 5,000,000 charged at 0.75%",
    category="edge",
    concept="se.test_design",
    feedback="Only one value can tell `>=` from `>`: the boundary itself. Include a row for exactly "
    "5,000,000, with the rate the agreement gives it.",
)
def catches_second_boundary(s):
    catches({"fee_rate": rate_card(inclusive_second=False)}, "moves into the 0.50% band only above 5,000,000, not at it")


@check(
    "Your tests notice a band that starts too early",
    category="edge",
    concept="se.test_design",
    feedback="A boundary can be in the wrong place as well as the wrong way round. A row just below each "
    "boundary, such as 999,999.99 and 4,999,999.99, fixes where the band begins.",
)
def catches_drifted_boundary(s):
    catches({"fee_rate": rate_card(first=900_000)}, "starts the 0.75% band at 900,000")
    catches({"fee_rate": rate_card(second=4_000_000)}, "starts the 0.50% band at 4,000,000")


@check(
    "Your tests notice negative assets being accepted",
    category="edge",
    concept="py.exceptions",
    feedback="A promise to refuse bad input needs a test of its own: call `fee_rate` with a negative "
    "value inside `with pytest.raises(ValueError):`.",
)
def catches_negative_assets(s):
    catches({"fee_rate": rate_card(refuse_negative=False)}, "accepts negative assets and returns a rate for them")


@check(
    "Your tests notice a household billed one account at a time",
    concept="se.test_design",
    feedback="Choose the fixture's accounts so that the answer depends on combining them: accounts that "
    "sit in lower bands separately and reach a higher band together. Then assert the fee on the "
    "combined value, worked out from the agreement.",
)
def catches_separate_billing(s):
    catches({"household_fee": bills_accounts_separately}, "works out a fee for each account and adds the fees up")


@check(
    "Your tests notice the household's dict being changed",
    concept="py.pure_functions",
    feedback="The promise is that the dict is not modified. Copy it before the call, with "
    "`before = dict(household)`, and assert afterwards that the original still equals the copy.",
)
def catches_mutation(s):
    catches({"household_fee": empties_the_dict}, "returns the right fee but empties the dict it was given")
