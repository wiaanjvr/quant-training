import pandas as pd

from qcheck import check, expect


def dates():
    x = pd.date_range("2032-01-01", periods=42, freq="D")
    return list(x[::-1]) + [x[10], x[20]]


@check(
    "The six future blocks follow their own development dates",
    concept="qr.walk_forward",
    feedback="Sort and deduplicate, then slice train dates followed by test dates and move the start by test.",
)
def standard(s):
    got = s.call("test_windows", dates(), 12, 4)
    ordered = pd.DatetimeIndex(sorted(set(pd.to_datetime(dates()))))
    expect.equal(len(got), 7, what="len(test_windows(...))")
    for number, (development, future) in enumerate(got):
        start = number * 4
        pd.testing.assert_index_equal(development, ordered[start : start + 12])
        pd.testing.assert_index_equal(future, ordered[start + 12 : start + 16])
        expect.true(
            future[0] > development[-1],
            "Every future block must begin after its development window.",
        )


@check(
    "A short record returns no invented window",
    category="edge",
    concept="qr.out_of_sample_discipline",
    feedback="There must be at least train plus test distinct dates; do not return a partial future block.",
)
def short(s):
    got = s.call("test_windows", pd.date_range("2033-01-01", periods=10), 8, 3)
    expect.equal(got, [], what="test_windows(short)")


@check(
    "Future blocks do not overlap",
    category="edge",
    concept="qr.walk_forward",
    feedback="Advancing by test dates makes complete future blocks consecutive rather than repeatedly scoring the same date.",
)
def disjoint(s):
    got = s.call("test_windows", dates(), 10, 5)
    for previous, current in zip(got, got[1:]):
        expect.true(
            previous[1][-1] < current[1][0],
            "A test date must occur in at most one future block.",
        )


@check(
    "Invalid window sizes are refused",
    category="edge",
    concept="qr.out_of_sample_discipline",
    feedback="Training and test sizes must both be positive integers.",
)
def invalid(s):
    expect.raises(ValueError, s.fn("test_windows"), dates(), 0, 4)
    expect.raises(ValueError, s.fn("test_windows"), dates(), 4, 0)
    expect.raises(ValueError, s.fn("test_windows"), dates(), 12.5, 4)
    expect.raises(ValueError, s.fn("test_windows"), dates(), 12, True)


@check(
    "The dated input keeps its order",
    category="quality",
    concept="qr.walk_forward",
    feedback="Convert, sort and deduplicate in a new DatetimeIndex rather than changing the caller's list or Index.",
)
def no_mutation(s):
    original = list(dates())
    s.expect_no_mutation("test_windows", original, 12, 4)


@check(
    "Hidden check: duplicate dates do not create extra windows",
    hidden=True,
    category="correctness",
    concept="qr.walk_forward",
    feedback="A hidden input repeats dates. Window lengths count distinct dates, so remove duplicates before the loop.",
)
def duplicates(s):
    x = pd.date_range("2034-01-01", periods=30, freq="D")
    got = s.call("test_windows", list(x) * 2, 10, 5)
    expect.equal(len(got), 4, what="duplicate-date window count")
    expect.equal(len(got[-1][1]), 5, what="last future block size")
