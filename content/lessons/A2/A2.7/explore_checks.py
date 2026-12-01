import tracemalloc
from itertools import groupby

from qcheck import check, expect


def _records_in_sample():
    with open("ticks_sample.csv") as handle:
        return sum(1 for line in handle) - 1


def _number(value, name):
    expect.true(
        isinstance(value, (int, float)) and not isinstance(value, bool),
        f"`{name}` should be a number, but it is {value!r}.",
    )
    return value


@check("the stream was counted twice and the second count was empty")
def e1(s):
    remaining = _number(s.var("remaining"), "remaining")
    second_pass = _number(s.var("second_pass"), "second_pass")
    expect.equal(remaining, _records_in_sample() - 1, what="remaining")
    expect.equal(second_pass, 0, what="second_pass")


@check("the lazy total was measured and holds far less memory")
def e2(s):
    total_lazy = s.fn("total_lazy")
    peak_lazy = _number(s.var("peak_lazy"), "peak_lazy")
    expected = s.fn("total_eager")()
    expect.equal(total_lazy(), expected, what="total_lazy()")
    tracemalloc.start()
    total_lazy()
    measured = tracemalloc.get_traced_memory()[1] / 1024
    tracemalloc.stop()
    peak_eager = _number(s.var("peak_eager"), "peak_eager")
    expect.true(
        measured < peak_eager / 5,
        f"`total_lazy()` still holds about {measured:,.0f} KB at its peak, against {peak_eager:,.0f} KB for the "
        "eager version. Is there a list, or a pair of square brackets, left in it?",
    )
    expect.true(
        0 < peak_lazy < peak_eager / 5,
        f"`peak_lazy` is {peak_lazy!r}. Store what `peak_kb(total_lazy)` returns.",
    )


@check("groupby was counted on unsorted and on sorted tickers")
def e3(s):
    tickers = s.var("tickers")
    expect.true(isinstance(tickers, list) and len(tickers) > 3, "`tickers` should still be the list of tickers")
    with open("ticks_sample.csv") as handle:
        next(handle)
        as_read = [line.split(",")[1] for _, line in zip(range(len(tickers)), handle)]
    runs = _number(s.var("runs"), "runs")
    groups = _number(s.var("groups"), "groups")
    # `tickers` may have been sorted in place by now, so accept the count for the order it was read in.
    expect.true(
        runs in (len(list(groupby(as_read))), len(list(groupby(tickers)))) and runs > len(set(tickers)),
        f"`runs` is {runs!r}. Store the number of groups that `groupby(tickers)` makes before any sorting: "
        "`len(list(groupby(tickers)))`.",
    )
    expect.equal(groups, len(set(tickers)), what="groups")
