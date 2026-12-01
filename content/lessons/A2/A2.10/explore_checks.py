from qcheck import check, expect


@check("the book and the price list were doubled")
def e1(s):
    expect.true(s.var("SECURITIES") == 3_000, "change `SECURITIES` to 3_000 and run again")
    expect.true(len(s.var("prices")) == 3_000, "`prices` should be rebuilt from the new `SECURITIES`")


@check("a dict lookup gives the same total")
def e2(s):
    lookup = s.var("price_by_ticker")
    expect.true(
        isinstance(lookup, dict) and len(lookup) == len(s.var("prices")),
        "`price_by_ticker` should be a dict with one entry for every row of `prices`",
    )
    expect.true(callable(s.ns.get("value_book_fast")), "write a function called `value_book_fast`")
    slow_total = s.var("slow_total")
    fast_total = s.var("fast_total")
    expect.true(
        isinstance(fast_total, (int, float)) and abs(fast_total - slow_total) <= 1e-6 * max(1.0, abs(slow_total)),
        "`fast_total` should be the same total as `slow_total`",
    )


@check("the speed-up was measured")
def e3(s):
    speedup = s.var("speedup")
    expect.true(
        isinstance(speedup, (int, float)) and not isinstance(speedup, bool),
        "`speedup` should be a number: the slow time divided by the fast time",
    )
    expect.true(speedup > 2, "`speedup` should be the slow time divided by the fast time, which is well above 1")
