import math

from qcheck import check, expect


@check("timed keeps the function's name and docstring")
def e1(s):
    function = s.fn("position_value")
    expect.true(
        getattr(function, "__wrapped__", None) is not None,
        "`position_value` should still be decorated with `@timed`, and `timed` should use `@functools.wraps(func)`",
    )
    expect.equal(function.__name__, "position_value", what="position_value.__name__")
    expect.true(bool(function.__doc__), "`position_value.__doc__` should be the original docstring")


@check("paths is cached and paths(60, 30) was computed")
def e2(s):
    function = s.fn("paths")
    expect.true(hasattr(function, "cache_info"), "decorate `paths` with `@functools.lru_cache(maxsize=None)`")
    expect.equal(s.var("big"), math.comb(60, 30), what="big")


@check("a cached live price went stale")
def e3(s):
    function = s.fn("latest_price")
    expect.true(hasattr(function, "cache_info"), "decorate `latest_price` with `@functools.lru_cache(maxsize=None)`")
    feed = s.var("feed")
    stale = s.var("stale")
    expect.true(isinstance(feed, dict) and "FNM" in feed, "`feed` should still be the dict of prices")
    expect.true(
        isinstance(stale, (int, float)) and stale != feed["FNM"],
        "change `feed[\"FNM\"]` after the first call, then store a second `latest_price(\"FNM\")` in `stale`",
    )
    expect.true(function.cache_info().hits >= 1, "ask for the same ticker twice so that the cache answers the second time")
