import sys
from pathlib import Path

import pytest
from qcheck import check, expect

CODE_FILE = "returns.py"
TEST_FILE = "test_returns.py"


def _exit_code(s):
    value = s.var("exit_code")
    expect.true(isinstance(value, int), "keep the result of `pytest.main(...)` in `exit_code`")
    return int(value)


def _dividend_case():
    """What the player's returns.py makes of the case with a dividend (0.07 when dividends are counted)."""
    module = sys.modules.get("returns")
    expect.true(module is not None and hasattr(module, "total_return"), "keep `total_return` in `returns.py` and let pytest run")
    try:
        return module.total_return(100.0, 104.0, 3.0)
    except Exception:
        return None


def _test_source():
    path = Path(TEST_FILE)
    expect.true(path.exists(), "keep writing the tests to `test_returns.py`")
    return path.read_text(encoding="utf-8")


class _Recorder:
    """Collects the outcome of each test from a pytest run."""

    def __init__(self):
        self.outcomes = {}

    def pytest_runtest_logreport(self, report):
        if report.when == "call" or report.outcome == "failed":
            self.outcomes[report.nodeid] = report.outcome


@check("Tuesday's change made, and a test fails")
def e1(s):
    value = _dividend_case()
    expect.true(
        isinstance(value, float) and abs(value - 0.04) < 1e-9,
        "delete `+ dividends` from the last line of `returns.py`, so that the dividend is no longer counted",
    )
    expect.equal(_exit_code(s), 1, what="exit_code")


@check("approx removed from a float comparison, and a test fails on correct code")
def e2(s):
    value = _dividend_case()
    expect.true(isinstance(value, float) and abs(value - 0.07) < 1e-9, "put `+ dividends` back first, so that the code is correct")
    expect.true(_test_source().count("approx") < 2, "replace `pytest.approx(0.07)` with plain `0.07` in the test file")
    expect.equal(_exit_code(s), 1, what="exit_code")


@check("a parametrised test with at least three rows passes")
def e3(s):
    expect.true("parametrize" in _test_source(), "add a test decorated with `@pytest.mark.parametrize` to the test file")
    expect.equal(_exit_code(s), 0, what="exit_code")
    recorder = _Recorder()
    pytest.main(["-q", "-p", "no:cacheprovider", TEST_FILE], plugins=[recorder])
    rows = [name for name, outcome in recorder.outcomes.items() if "[" in name and outcome == "passed"]
    expect.true(len(rows) >= 3, f"the parametrised test should have at least three rows that pass; {len(rows)} ran and passed")
