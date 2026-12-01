import numpy as np

from qcheck import CheckFailed, check, expect


def run(s, *args):
    what = f"worst_days{args}"
    try:
        result = s.call("worst_days", *args)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise
    expect.true(isinstance(result, np.ndarray), f"`{what}` should return a NumPy array, not a {type(result).__name__}.")
    expect.true(result.shape == (args[1],), f"`{what}` has shape {result.shape}; it should be ({args[1]},).")
    return result


@check(
    "Each scenario's worst day, drawn exactly as specified",
    concept="ds.numpy_random",
    feedback="Create `rng = np.random.default_rng(seed)` inside the function and draw "
    "`rng.normal(0.0, vol, size=(days, scenarios))` in one call: any other shape or order of draws gives "
    "different scenarios from the same seed. Each scenario is a column, so its worst day is the minimum "
    "down `axis=0`.",
)
def as_specified(s):
    result = run(s, 2026, 500, 63, 0.011)
    draws = np.random.default_rng(2026).normal(0.0, 0.011, size=(63, 500))
    expected = [float(min(draws[:, j])) for j in range(500)]
    for j, (got, want) in enumerate(zip(result.tolist(), expected)):
        if abs(got - want) > 1e-15:
            raise CheckFailed(f"`worst_days(2026, 500, 63, 0.011)[{j}]` should be {want!r}, but it is {got!r}.")


@check(
    "The same seed gives the same answer; another seed does not",
    concept="ds.numpy_random",
    feedback="A generator created once outside the function moves on with every call, so the second call "
    "gives different numbers; a generator with no seed differs on every run. Create it from `seed` inside "
    "the function.",
)
def reproducible(s):
    first = run(s, 7, 200, 63, 0.011)
    again = run(s, 7, 200, 63, 0.011)
    expect.true(np.array_equal(first, again), "Two calls of `worst_days(7, 200, 63, 0.011)` gave different results.")
    other = run(s, 8, 200, 63, 0.011)
    expect.true(not np.array_equal(first, other), "Seeds 7 and 8 gave identical results: is the seed being used?")


@check(
    "NumPy's global random state is left alone",
    category="quality",
    concept="ds.numpy_random",
    feedback="`np.random.seed` and `np.random.normal` use one generator shared by all the code in the "
    "program. Seeding it or drawing from it changes the numbers someone else's simulation gets. A Generator "
    "from `np.random.default_rng(seed)` is yours alone.",
)
def global_state(s):
    np.random.seed(11)
    expected_next = np.random.random()
    np.random.seed(11)
    run(s, 5, 10, 63, 0.011)
    expect.true(np.random.random() == expected_next, "After `worst_days(5, 10, 63, 0.011)` the global random stream had moved.")


@check(
    "A single scenario, and a single day, keep their shapes",
    category="edge",
    concept="ds.numpy_vectorisation",
    feedback="With one day, each scenario's worst day is its only day; with one scenario there is one "
    "result in an array of shape `(1,)`. The same `min(axis=0)` handles both.",
)
def thin(s):
    one_day = run(s, 3, 50, 1, 0.02)
    expect.true(
        np.array_equal(one_day, np.random.default_rng(3).normal(0.0, 0.02, size=(1, 50))[0]),
        "With one day per scenario, each worst day should be that day's return.",
    )
    one = run(s, 4, 1, 63, 0.011)
    expect.close(float(one[0]), float(np.random.default_rng(4).normal(0.0, 0.011, size=(63, 1)).min()), tol=1e-15, what="worst_days(4, 1, 63, 0.011)[0]")
