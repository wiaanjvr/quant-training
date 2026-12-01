from qcheck import check, expect


@check("Gold: the first call and the leverage", concept="fin.leverage_margin",
       feedback="The position can lose initial - maintenance before the call: USD 1,200 on 100 ounces is USD 12 an ounce. Leverage is the gold controlled over the deposit.")
def gold(s):
    result = s.call("first_call", 2081.55, 100, 12_000.0, 10_800.0)
    expect.true(isinstance(result, tuple) and len(result) == 2, f"`first_call(...)` should return (trigger, leverage); it returned {result!r}.")
    expect.close(result[0], 2081.55 - 12.0, kind="closed_form", what="the trigger price")
    expect.close(result[1], 2081.55 * 100 / 12_000.0, kind="closed_form", what="the leverage")


@check("A short position's trigger is above the price", category="edge", concept="fin.leverage_margin")
def short(s):
    trigger, _ = s.call("first_call", 60.0, 1_000, 6_000.0, 4_500.0, long=False)
    expect.close(trigger, 61.5, kind="closed_form", what="the short trigger price")


@check("Brent: a wider cushion", concept="fin.leverage_margin")
def brent(s):
    trigger, leverage = s.call("first_call", 55.71, 1_000, 6_000.0, 4_500.0)
    expect.close(trigger, 54.21, kind="closed_form", what="the trigger price")
    expect.close(leverage, 55.71 * 1_000 / 6_000.0, kind="closed_form", what="the leverage")
