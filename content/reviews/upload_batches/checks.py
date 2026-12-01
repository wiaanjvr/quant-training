from itertools import islice

from qcheck import CheckFailed, check, expect

STREAM = (
    "A stream has no length and cannot be sliced or indexed. Turn the argument into one iterator with "
    "`iter(items)` and take from that, so that a list and a generator are read in the same way."
)


def run(s, what, *args):
    """Call batches without copying its arguments: a stream cannot be copied."""
    function = s.fn("batches")
    try:
        return function(*args)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def take(result, count, what):
    """Up to `count` batches from what the player's function gave back."""
    if result is None:
        raise CheckFailed(f"`{what}` gave None. A generator function needs a `yield`.")
    try:
        return list(islice(iter(result), count))
    except CheckFailed:
        raise
    except TypeError:
        raise CheckFailed(f"`{what}` should give something a `for` loop can read, but it gave {result!r}.") from None
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"Reading from `{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


class Confirmations:
    """An endless stream of confirmation numbers that counts how many have been taken."""

    def __init__(self, limit=5_000):
        self.taken = 0
        self.limit = limit

    def __iter__(self):
        return self

    def __next__(self):
        if self.taken >= self.limit:
            raise CheckFailed(
                f"Your code took {self.limit:,} confirmations from a stream that never ends and was still "
                "asking for more before yielding a batch. A batch is ready the moment it is full."
            )
        self.taken += 1
        return self.taken


@check("Five confirmations in batches of two", concept="py.generators")
def splits(s):
    what = "batches([1, 2, 3, 4, 5], 2)"
    found = take(run(s, what, [1, 2, 3, 4, 5], 2), 20, what)
    expect.equal(found, [[1, 2], [3, 4], [5]], what=f"list({what})")
    expect.true(all(isinstance(batch, list) for batch in found), f"Every batch from `{what}` should be a list.")


@check(
    "No batch is ever empty",
    category="edge",
    concept="py.generators",
    feedback="When the items divide exactly, the stream ends just as a batch fills. The next attempt to "
    "take from it gives nothing, and nothing is not a batch.",
)
def no_empty_batch(s):
    what = "batches([1, 2, 3, 4], 2)"
    expect.equal(take(run(s, what, [1, 2, 3, 4], 2), 20, what), [[1, 2], [3, 4]], what=f"list({what})")
    what = "batches([], 50)"
    expect.equal(take(run(s, what, [], 50), 20, what), [], what=f"list({what})")


@check("A batch size of one, and a batch size larger than the stream", category="edge", concept="py.generators")
def extreme_sizes(s):
    what = 'batches(["a", "b", "c"], 1)'
    expect.equal(take(run(s, what, ["a", "b", "c"], 1), 20, what), [["a"], ["b"], ["c"]], what=f"list({what})")
    what = 'batches(["a", "b", "c"], 50)'
    expect.equal(take(run(s, what, ["a", "b", "c"], 50), 20, what), [["a", "b", "c"]], what=f"list({what})")


@check("The stream may be a generator, which can be read only once", concept="py.lazy_pipelines", feedback=STREAM)
def from_generator(s):
    what = "batches(a_generator_of_seven_confirmations, 3)"
    found = take(run(s, what, (number for number in range(1, 8)), 3), 20, what)
    expect.equal(found, [[1, 2, 3], [4, 5, 6], [7]], what=f"list({what})")


@check(
    "Each batch is yielded as soon as it is full, from a stream that never ends",
    category="edge",
    concept="py.lazy_pipelines",
    feedback="The portal should receive the first fifty confirmations when the fiftieth arrives, not when "
    "the market closes. Yield each batch as it fills, and take nothing from the stream that the batch "
    "does not need.",
)
def lazy(s):
    stream = Confirmations()
    what = "batches(endless_stream, 50)"
    result = run(s, what, stream, 50)
    expect.true(
        stream.taken == 0,
        f"`{what}` took {stream.taken:,} confirmations before anybody asked for a batch.",
    )
    first = take(result, 1, what)
    expect.equal(first, [list(range(1, 51))], what=f"the first batch of {what}")
    expect.true(
        stream.taken == 50,
        f"The first batch of fifty should take exactly 50 confirmations from the stream; yours took {stream.taken:,}.",
    )
    second = take(result, 1, what)
    expect.equal(second, [list(range(51, 101))], what=f"the second batch of {what}")
    expect.true(
        stream.taken == 100,
        f"Two batches of fifty should take exactly 100 confirmations from the stream; yours took {stream.taken:,}.",
    )


@check("The caller's list is left as it was", category="quality", concept="py.generators")
def leaves_input(s):
    confirmations = ["c1", "c2", "c3", "c4", "c5"]
    take(run(s, "batches(confirmations, 2)", confirmations, 2), 20, "batches(confirmations, 2)")
    expect.equal(confirmations, ["c1", "c2", "c3", "c4", "c5"], what="confirmations, after batching it")
