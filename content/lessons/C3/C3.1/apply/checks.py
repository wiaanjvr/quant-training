from qcheck import CheckFailed, check, expect

HVU_PATH = [0.12, 0.10, 0.08, 0.07, 0.06]


def reference(d0, path, g_terminal, r):
    """Independent route: walk the dividends one year at a time, then add a long explicit tail.

    The tail is summed for 4,000 years beyond the path instead of using the Gordon formula, so the
    terminal term is checked against the series it stands for."""
    dividend, explicit, year = d0, 0.0, 0
    for g in path:
        year += 1
        dividend *= 1 + g
        explicit += dividend / (1 + r) ** year
    tail = 0.0
    tail_dividend = dividend
    for k in range(1, 4001):
        tail_dividend *= 1 + g_terminal
        tail += tail_dividend / (1 + r) ** (year + k)
    return {"explicit": explicit, "terminal": tail, "value": explicit + tail}


def result_of(s, *args, what):
    out = s.call("multi_stage_value", *args)
    if not isinstance(out, dict):
        raise CheckFailed(f"`{what}` should return a dict, but it returned {type(out).__name__}.")
    keys = sorted(out)
    if keys != ["explicit", "terminal", "value"]:
        raise CheckFailed(f"`{what}` should have exactly the keys 'explicit', 'terminal' and 'value'; it has {keys}.")
    return out


def compare(s, args, what, parts=("explicit", "terminal", "value")):
    out = result_of(s, *args, what=what)
    ref = reference(*args)
    for part in parts:
        expect.close(out[part], ref[part], rel=1e-9, what=f'{what}["{part}"]')
    return out


@check(
    "Highveld: growth fading from 12% to 6%, then 5%, at 11.65%",
    concept="val.multi_stage_ddm",
    feedback="Grow the dividend year by year along the path, discount each by its year, then add a Gordon value "
    "that stands at the end of the last explicit year.",
)
def highveld(s):
    compare(s, (17.7946, HVU_PATH, 0.05, 0.1165), "multi_stage_value(17.7946, [0.12, 0.10, 0.08, 0.07, 0.06], 0.05, 0.1165)")


@check(
    "The explicit years are valued correctly on their own",
    concept="val.present_value",
    feedback="The explicit part is only the dividends of the listed years. Year 1's dividend is the last "
    "dividend grown once by the first rate; each is discounted by its own year.",
)
def explicit_part(s):
    compare(s, (2.0, [0.10, 0.10, 0.10], 0.03, 0.09), "multi_stage_value(2.0, [0.10, 0.10, 0.10], 0.03, 0.09)",
            parts=("explicit",))


@check(
    "The terminal value is discounted from the end of the explicit years",
    concept="val.multi_stage_ddm",
    feedback="The Gordon formula gives a value one year before its first dividend. Applied to the dividend in "
    "year n + 1, it is a value standing at year n, so it is discounted by n years: not n + 1, and not zero.",
)
def terminal_part(s):
    compare(s, (2.0, [0.10, 0.10, 0.10], 0.03, 0.09), "multi_stage_value(2.0, [0.10, 0.10, 0.10], 0.03, 0.09)",
            parts=("terminal",))


@check("The value is the sum of the two parts", concept="val.multi_stage_ddm")
def parts_add_up(s):
    out = result_of(s, 17.7946, HVU_PATH, 0.05, 0.1165, what="multi_stage_value(...) for Highveld")
    expect.close(out["value"], out["explicit"] + out["terminal"], rel=1e-12, what='result["value"]')


@check(
    "An empty path is the Gordon model",
    category="edge",
    concept="val.gordon_growth",
    feedback="With no explicit years, the explicit part is zero and the terminal value is today's Gordon value, "
    "discounted by zero years. `last_dividend` itself is the dividend to grow.",
)
def empty_path(s):
    out = result_of(s, 3.3283, [], 0.03, 0.07, what="multi_stage_value(3.3283, [], 0.03, 0.07)")
    expect.close(out["explicit"], 0.0, tol=1e-12, what='multi_stage_value(3.3283, [], 0.03, 0.07)["explicit"]')
    expect.close(out["value"], 3.3283 * 1.03 / 0.04, rel=1e-9, what='multi_stage_value(3.3283, [], 0.03, 0.07)["value"]')


@check(
    "A path equal to the terminal rate gives the Gordon value",
    category="numerical",
    concept="val.multi_stage_ddm",
    feedback="If growth is 4% in every explicit year and 4% thereafter, the stream is one constant-growth stream, "
    "and the split into two stages must not change its value.",
)
def constant_path(s):
    out = result_of(s, 5.0, [0.04] * 7, 0.04, 0.10, what="multi_stage_value(5.0, [0.04] * 7, 0.04, 0.10)")
    expect.close(out["value"], 5.0 * 1.04 / 0.06, rel=1e-9, what='multi_stage_value(5.0, [0.04] * 7, 0.04, 0.10)["value"]')


@check(
    "Terminal growth at or above the rate is refused; explicit growth above it is not",
    category="edge",
    concept="val.multi_stage_ddm",
    feedback="Only the terminal stage lasts for ever, so only terminal growth must be below the required return. "
    "A few years of growth above it have a finite value.",
)
def guards(s):
    fn = s.fn("multi_stage_value")
    expect.raises(ValueError, fn, 2.0, [0.05], 0.09, 0.09, what="multi_stage_value(2.0, [0.05], 0.09, 0.09)")
    what = "multi_stage_value(2.0, [0.15, 0.15, 0.15], 0.04, 0.12)"
    out = result_of(s, 2.0, [0.15, 0.15, 0.15], 0.04, 0.12, what=what)
    expect.true(out["value"] > 0, f"`{what}` should be a positive value; explicit growth above the rate is allowed.")


@check(
    "growth_path is not changed",
    category="quality",
    concept="val.multi_stage_ddm",
    feedback="Callers reuse their growth paths for other scenarios. Build a new array from the path instead of "
    "modifying the list you were given.",
)
def no_mutation(s):
    s.expect_no_mutation("multi_stage_value", 17.7946, list(HVU_PATH), 0.05, 0.1165)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.multi_stage_ddm",
    feedback="A hidden case cuts the dividend for two years before it recovers, and another uses a long explicit "
    "stage. Negative growth rates and long paths need no special handling if each year's dividend is the previous "
    "one times one plus that year's rate.",
)
def awkward_paths(s):
    compare(s, (6.0, [-0.25, -0.10, 0.05, 0.08], 0.03, 0.095), "a path with a dividend cut")
    long_path = [0.09 - 0.0025 * k for k in range(20)]
    compare(s, (1.25, long_path, 0.04, 0.085), "a twenty-year path")
