import math

from qcheck import CheckFailed, check, expect, short

KEYS = ["net_margin", "asset_turnover", "equity_multiplier", "roe"]


def result_of(s, *args):
    out = s.call("dupont", *args)
    if not isinstance(out, dict) or sorted(out) != sorted(KEYS):
        raise CheckFailed(f"`dupont(...)` should return a dict with the keys {KEYS}; it returned {short(out)}.")
    return out


@check("The two insurers decomposed", concept="fin.roe_dupont",
       feedback="Net margin = net income / revenue; asset turnover = revenue / total assets; equity multiplier = total "
       "assets / total equity; ROE = net income / total equity.")
def insurers(s):
    a = result_of(s, 84.0, 600.0, 1500.0, 600.0)
    b = result_of(s, 126.0, 1050.0, 7000.0, 900.0)
    for got, want, name in [(a, (0.14, 0.4, 2.5, 0.14), "first"), (b, (0.12, 0.15, 7000.0 / 900.0, 0.14), "second")]:
        for key, value in zip(KEYS, want):
            expect.close(got[key], value, tol=1e-12, what=f"{name}[{key!r}]")
        expect.close(got["net_margin"] * got["asset_turnover"] * got["equity_multiplier"], got["roe"], tol=1e-12,
                     what=f"the product of {name}'s three components")


@check("The more leveraged insurer", concept="fin.roe_dupont",
       feedback="Compare the equity multipliers: the second insurer runs a balance sheet almost eight times its equity.")
def leverage(s):
    a = result_of(s, 84.0, 600.0, 1500.0, 600.0)
    b = result_of(s, 126.0, 1050.0, 7000.0, 900.0)
    expect.equal(s.call("more_leveraged", a, b), "second", what="more_leveraged(first, second)")
    expect.equal(s.call("more_leveraged", b, a), "first", what="more_leveraged(second, first)")


@check("Non-positive equity gives NaN everywhere", category="edge", concept="fin.roe_dupont",
       feedback="With zero or negative equity, ROE and the equity multiplier mean nothing; return NaN for all four.")
def negative_equity(s):
    out = result_of(s, 10.0, 100.0, 200.0, -5.0)
    expect.true(all(math.isnan(out[k]) for k in KEYS), f"All four values should be NaN when equity is negative; they are {out}.")
