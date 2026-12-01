from qcheck import check, expect


def tv_ref(f, w, g):
    """Independent route: sum a very long stream of growing cash flows, one year at a time."""
    total, term = 0.0, f
    for _ in range(20000):
        term *= (1 + g) / (1 + w)
        total += term
    return total                      # the stream's value one year before its first cash flow


@check(
    "terminal_value_growth: BKL at 5%",
    concept="val.terminal_growth",
    feedback="The terminal value is the first cash flow after the forecast, the final year's FCFF grown once, divided "
    "by WACC minus growth.",
)
def bkl_growth(s):
    got = s.call("terminal_value_growth", 125.96, 0.144, 0.05)
    expect.close(got, tv_ref(125.96, 0.144, 0.05), rel=1e-9, what="terminal_value_growth(125.96, 0.144, 0.05)")


@check(
    "terminal_value_growth refuses growth at or above the WACC",
    category="edge",
    concept="val.terminal_growth",
    feedback="A cash flow growing as fast as the discount rate, or faster, has no finite value. Raise ValueError.",
)
def guard(s):
    expect.raises(ValueError, s.fn("terminal_value_growth"), 125.96, 0.144, 0.144, what="terminal_value_growth(125.96, 0.144, 0.144)")


@check("terminal_value_multiple: BKL at 10.4 times", concept="val.exit_multiple")
def bkl_multiple(s):
    s.expect_call("terminal_value_multiple", 304.95, 10.4, returns=304.95 * 10.4, rel=1e-12)


@check(
    "implied_growth: the committee's exit multiple",
    concept="val.terminal_sanity",
    feedback="Rearrange the perpetuity formula for g: multiply out the denominator and collect the terms in g. The "
    "result for BKL's 10.4 times exit multiple is about ten per cent a year.",
)
def exit_growth(s):
    tv = 304.95 * 10.4
    got = s.call("implied_growth", tv, 125.96, 0.144)
    expect.close(got, (0.144 * tv - 125.96) / (tv + 125.96), kind="rate", what="implied_growth(3171.48, 125.96, 0.144)")


@check(
    "A perpetuity value translated back gives its own growth rate",
    category="numerical",
    concept="val.terminal_sanity",
    feedback="`implied_growth` must exactly invert `terminal_value_growth`. If it misses by a little, check whether "
    "the final cash flow is grown once in one formula and not in the other.",
)
def round_trip(s):
    for f, w, g in [(125.96, 0.144, 0.05), (40.0, 0.09, 0.025), (12.5, 0.12, -0.02)]:
        tv = s.call("terminal_value_growth", f, w, g)
        back = s.call("implied_growth", tv, f, w)
        expect.close(back, g, kind="rate", what=f"implied_growth(terminal_value_growth({f}, {w}, {g}), {f}, {w})")


@check("implied_multiple: what 5% growth is worth in EBITDA", concept="val.ev_ebitda")
def growth_multiple(s):
    tv = 125.96 * 1.05 / 0.094
    s.expect_call("implied_multiple", tv, 304.95, returns=tv / 304.95, rel=1e-12)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.terminal_sanity",
    feedback="A hidden case uses a terminal value so low that only a shrinking cash flow could justify it. The "
    "implied growth is then negative, and that is the answer to report.",
)
def negative(s):
    got = s.call("implied_growth", 600.0, 125.96, 0.144)
    expect.close(got, (0.144 * 600.0 - 125.96) / (600.0 + 125.96), kind="rate", what="implied_growth on a hidden case")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.terminal_growth",
    feedback="A hidden case uses zero growth: a flat perpetuity, final FCFF over the WACC. Nothing special is needed.",
)
def zero_growth(s):
    s.expect_call("terminal_value_growth", 80.0, 0.10, 0.0, returns=800.0, rel=1e-12)
