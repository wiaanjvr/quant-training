from qcheck import check, expect

HOLDINGS = {"EUR": (4_000_000, 4_080_000), "USD": (2_500_000, 2_475_000), "GBP": (600_000, 618_000)}
R0 = {"EUR": 1.036074, "GBP": 1.202567}
R1 = {"EUR": 1.120523, "GBP": 1.240297}


def ref(holdings, r0, r1, base):
    usd = lambda r, c: 1.0 if c == "USD" else r[c]
    s = e = k = 0.0
    for c, (v0, v1) in holdings.items():
        s += v0 * usd(r0, c) / usd(r0, base)
        e += v1 * usd(r1, c) / usd(r1, base)
        k += v1 * usd(r0, c) / usd(r0, base)
    return e / s - 1, k / s - 1, (e / s) / (k / s) - 1


def run(s, holdings, r0, r1, base):
    result = s.call("currency_split", {c: tuple(v) for c, v in holdings.items()}, dict(r0), dict(r1), base)
    expect.true(isinstance(result, tuple) and len(result) == 3, f"`currency_split(...)` should return (total, constant, effect); it returned {result!r}.")
    return result


@check("The foundation's year in euros, split", concept="fin.fx_return",
       feedback="Convert each currency at its own date's rate for the total, and the end values at the start rates for the constant-currency return. The effect is the ratio of the two growth factors, minus one.")
def foundation(s):
    got, want = run(s, HOLDINGS, R0, R1, "EUR"), ref(HOLDINGS, R0, R1, "EUR")
    for g, w, name in zip(got, want, ("total", "constant", "effect")):
        expect.close(g, w, kind="closed_form", what=name)


@check("Unchanged rates leave no currency effect", category="edge", concept="fin.fx_return")
def unchanged(s):
    _, _, effect = run(s, HOLDINGS, R0, R0, "EUR")
    expect.close(effect, 0.0, tol=1e-12, what="the effect when no rate moves")


@check("A dollar base, with USD in the rates", concept="fin.fx_return")
def dollar_base(s):
    r0, r1 = dict(R0, USD=1.0), dict(R1, USD=1.0)
    got, want = run(s, HOLDINGS, r0, r1, "USD"), ref(HOLDINGS, R0, R1, "USD")
    for g, w, name in zip(got, want, ("total", "constant", "effect")):
        expect.close(g, w, kind="closed_form", what=f"{name} in dollars")
