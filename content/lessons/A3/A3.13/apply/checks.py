import hashlib
import inspect
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from qcheck import CheckFailed, check, expect, short

DAILY = [0.012, -0.008, 0.003, -0.021, 0.017, 0.0, 0.006, -0.004, 0.009, -0.013, 0.002]


# ---- references and the mistakes the player's tests must notice --------------------------------------


def fingerprint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def expected_paths(daily, n_paths, seed, days=252):
    """The recipe, computed independently: draw index positions, then compound each row."""
    values = np.asarray(daily, dtype=float)
    positions = np.random.default_rng(seed).integers(0, len(values), size=(n_paths, days))
    return np.prod(1 + values[positions], axis=1) - 1


def reference_sha256_of(path):
    return fingerprint(path)


def reference_read(path, expected_sha256):
    actual = fingerprint(path)
    if actual != expected_sha256:
        raise ValueError(f"{path} has changed: expected {expected_sha256}, found {actual}")
    return pd.read_csv(path, parse_dates=["date"])


def reference_bootstrap(daily_returns, n_paths, seed, days=252):
    return expected_paths(daily_returns, n_paths, seed, days)


def unseeded_bootstrap(daily_returns, n_paths, seed, days=252):
    rng = np.random.default_rng()
    draws = rng.choice(np.asarray(daily_returns, dtype=float), size=(n_paths, days))
    return (1 + draws).prod(axis=1) - 1


def shared_generator_bootstrap():
    """A generator made from the first seed it sees and then kept, as a notebook's top cell would."""
    kept = {}

    def bootstrap(daily_returns, n_paths, seed, days=252):
        rng = kept.setdefault("rng", np.random.default_rng(seed))
        draws = rng.choice(np.asarray(daily_returns, dtype=float), size=(n_paths, days))
        return (1 + draws).prod(axis=1) - 1

    return bootstrap


def unchecked_read(path, expected_sha256):
    return pd.read_csv(path, parse_dates=["date"])


CORRECT = {"sha256_of": reference_sha256_of, "read_pinned_prices": reference_read, "bootstrap_one_year": reference_bootstrap}


class NotRunnable(CheckFailed):
    """The player's tests cannot be called as they stand."""


def prepare(s):
    """Make the player's tests safe to call directly (pytest's own outcomes become AssertionErrors)."""
    if not s.tests():
        raise NotRunnable(
            "I could not find any test functions. A test is a function whose name starts with `test_`, "
            "defined at the top level of your file."
        )
    for name, test in s.tests().items():
        if getattr(test, "_prepared", False):
            continue
        required = [
            parameter.name
            for parameter in inspect.signature(test).parameters.values()
            if parameter.default is inspect.Parameter.empty
            and parameter.kind in (parameter.POSITIONAL_ONLY, parameter.POSITIONAL_OR_KEYWORD, parameter.KEYWORD_ONLY)
        ]
        if required:
            raise NotRunnable(
                f"`{name}` takes the argument `{required[0]}`. Each test is called directly with no arguments, "
                "so fixtures such as `tmp_path` cannot be used: write files under a name of your own in the workspace."
            )

        def prepared(test=test):
            try:
                return test()
            except (pytest.fail.Exception, pytest.skip.Exception) as outcome:
                raise AssertionError(str(outcome) or type(outcome).__name__) from None

        prepared._prepared = True
        s.ns[name] = prepared


def catches(s, replacement, fault):
    try:
        prepare(s)
    except NotRunnable:
        raise CheckFailed("Your tests cannot be run yet. The check on your tests passing says why.") from None
    reliable = {name for name, passed, _ in s.run_tests(dict(CORRECT)) if passed}
    if not reliable:
        raise CheckFailed("None of your tests passes against correct functions, so none can tell them from faulty ones.")
    caught = [name for name, passed, _ in s.run_tests({**CORRECT, **replacement}) if not passed and name in reliable]
    if not caught:
        raise CheckFailed(f"Every test of yours that passes against correct functions also passes against {fault}. No test notices.")


def write_bytes(name, data):
    Path(name).write_bytes(data)
    return name


TABLE = "date,ticker,close,volume\n2026-09-29,ALD,66.10,151000\n2026-09-30,ALD,66.43,148200\n"


# ---- checks ------------------------------------------------------------------------------------------


@check("sha256_of gives the file's SHA-256 fingerprint", concept="se.reproducibility")
def fingerprint_of_prices(s):
    s.expect_call("sha256_of", "prices.csv", returns=fingerprint("prices.csv"))


@check(
    "sha256_of fingerprints bytes: one changed digit, or Windows line endings, give a different fingerprint",
    category="edge",
    concept="se.reproducibility",
    feedback="Open the file in binary mode, `open(path, \"rb\")`, and hash exactly what is stored. Reading it "
    "as text translates `\\r\\n` into `\\n` on the way in, so two different files would get the same "
    "fingerprint, and the pin would no longer mean these exact bytes.",
)
def bytes_not_text(s):
    unix = write_bytes("pin_unix.csv", TABLE.encode("utf-8"))
    windows = write_bytes("pin_windows.csv", TABLE.replace("\n", "\r\n").encode("utf-8"))
    changed = write_bytes("pin_changed.csv", TABLE.replace("66.43", "66.44").encode("utf-8"))
    for name in (unix, windows, changed):
        s.expect_call("sha256_of", name, returns=fingerprint(name))


@check("read_pinned_prices returns the table, dates parsed, when the file is the one signed off", concept="se.reproducibility")
def pinned_read(s):
    name = write_bytes("pin_good.csv", TABLE.encode("utf-8"))
    table = s.call("read_pinned_prices", name, fingerprint(name))
    expect.true(isinstance(table, pd.DataFrame), f"`read_pinned_prices(path, fingerprint)` should return a DataFrame, but it returned {short(table)}.")
    expect.equal(len(table), 2, what="len(read_pinned_prices(path, fingerprint))")
    expect.true(
        pd.api.types.is_datetime64_any_dtype(table["date"]),
        f"The `date` column should be parsed as dates; its dtype is {table['date'].dtype}.",
    )


@check(
    "read_pinned_prices refuses a changed file with a ValueError naming the file and both fingerprints",
    category="edge",
    concept="se.reproducibility",
    feedback="Compute the fingerprint first and compare it with the one you were given; if they differ, "
    "raise `ValueError` before reading the data, and put the file and both fingerprints in the message. "
    "The person who has to find out what changed needs all three.",
)
def refuses_changed(s):
    name = write_bytes("pin_refused.csv", TABLE.encode("utf-8"))
    pinned = fingerprint(name)
    write_bytes(name, TABLE.replace("66.43", "66.44").encode("utf-8"))
    error = expect.raises(ValueError, s.fn("read_pinned_prices"), name, pinned, what="read_pinned_prices(path, pinned)")
    message = str(error)
    expect.true(name in message, f"The error message should name the file, {name}; it is {message!r}.")
    expect.true(
        pinned in message and fingerprint(name) in message,
        f"The error message should give both fingerprints, the pinned one and the one found; it is {message!r}.",
    )


@check(
    "bootstrap_one_year follows the committee's recipe exactly",
    category="numerical",
    concept="ds.numpy_random",
    feedback="The recipe: `rng = np.random.default_rng(seed)` inside the function; one call drawing an "
    "`(n_paths, days)` array with replacement from the daily returns; each row compounded, the product of "
    "(1 + r) minus 1. Drawing `(days, n_paths)`, or one path at a time with a fresh generator, gives "
    "different paths from the same seed.",
)
def recipe(s):
    result = s.call("bootstrap_one_year", list(DAILY), 400, 20260930)
    expect.true(isinstance(result, np.ndarray), f"`bootstrap_one_year(...)` should return a NumPy array, but it returned {short(result)}.")
    expect.equal(result.shape, (400,), what="bootstrap_one_year(daily, 400, 20260930).shape")
    expected = expected_paths(DAILY, 400, 20260930)
    for index in (0, 1, 199, 399):
        expect.close(float(result[index]), float(expected[index]), tol=1e-12, what=f"bootstrap_one_year(daily, 400, 20260930)[{index}]")
    expect.true(np.allclose(result, expected, rtol=0, atol=1e-12), "Some paths differ from the recipe.")
    short_year = s.call("bootstrap_one_year", pd.Series(DAILY), 30, 5, days=21)
    expect.true(np.allclose(short_year, expected_paths(DAILY, 30, 5, 21), rtol=0, atol=1e-12),
                "`bootstrap_one_year(daily, 30, 5, days=21)` does not follow the recipe; check that `days` is used.")


@check(
    "The same seed gives the same paths, another seed other paths, and the returns are left alone",
    category="edge",
    concept="ds.numpy_random",
    feedback="Make the generator from the seed on every call. A generator created once and reused carries "
    "on from where it stopped, so the second call with the same seed draws different numbers.",
)
def same_seed(s):
    daily = pd.Series(DAILY)
    first = s.expect_no_mutation("bootstrap_one_year", daily, 200, 42)
    second = s.call("bootstrap_one_year", daily, 200, 42)
    other = s.call("bootstrap_one_year", daily, 200, 43)
    for result in (first, second, other):
        expect.true(isinstance(result, np.ndarray), f"`bootstrap_one_year(...)` should return a NumPy array, but it returned {short(result)}.")
    expect.true(np.array_equal(first, second), "Two calls with seed 42 gave different paths.")
    expect.true(not np.array_equal(first, other), "Seeds 42 and 43 gave identical paths: is the seed used at all?")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.numpy_random",
    feedback="A hidden case seeds NumPy's global random state, calls your function between other code's "
    "draws and with other seeds in between, and checks that neither disturbs the other. Use only a "
    "generator made from the seed: `np.random.seed`, `np.random.choice` and their kind share one global "
    "state with every other piece of code in the process.",
)
def no_global_state(s):
    np.random.seed(123)
    _, keys, position, *_ = np.random.get_state()
    first = s.call("bootstrap_one_year", list(DAILY), 100, 7)
    _, keys_after, position_after, *_ = np.random.get_state()
    expect.true(np.array_equal(keys, keys_after) and position == position_after, "NumPy's global random state moved.")
    s.call("bootstrap_one_year", list(DAILY), 100, 8)
    np.random.random(5)
    again = s.call("bootstrap_one_year", list(DAILY), 100, 7)
    expect.true(np.array_equal(first, again), "The same seed gave different paths after other draws.")


@check(
    "Your tests pass against correct functions",
    concept="se.unit_tests",
    feedback="Every test must hold for correct functions. Write any file a test needs inside the test, under "
    "a name of your own, and compare arrays with `np.array_equal`.",
)
def tests_sound(s):
    prepare(s)
    failed = [(name, message) for name, passed, message in s.run_tests(dict(CORRECT)) if not passed]
    if failed:
        name, message = failed[0]
        raise CheckFailed(
            f"`{name}` fails against correct functions ({message}). A test that fails on correct code asserts "
            "something that is not true."
        )


@check(
    "Your tests notice a bootstrap that ignores its seed, and one that reuses a generator between calls",
    concept="se.unit_tests",
    feedback="Call `bootstrap_one_year` twice with the same arguments, in the same test, and assert the two "
    "results are identical. A single call cannot tell a reused generator from a fresh one: the first call is "
    "always right.",
)
def tests_catch_randomness(s):
    catches(s, {"bootstrap_one_year": unseeded_bootstrap}, "a bootstrap that makes an unseeded generator")
    catches(s, {"bootstrap_one_year": shared_generator_bootstrap()}, "a bootstrap that keeps the generator from its first call")


@check(
    "Your tests notice a read that never checks the fingerprint",
    concept="se.unit_tests",
    feedback="Write a small file, take its fingerprint with `sha256_of`, change one character, and assert "
    "with `pytest.raises(ValueError)` that `read_pinned_prices` refuses it.",
)
def tests_catch_unchecked(s):
    catches(s, {"read_pinned_prices": unchecked_read}, "a `read_pinned_prices` that reads any file without checking it")
