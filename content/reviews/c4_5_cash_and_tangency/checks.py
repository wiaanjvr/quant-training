from qcheck import check, expect, short


def mix(s, *args):
    got = s.call("cml_mix", *args)
    expect.true(isinstance(got, dict) and {"risky_share", "cash_share", "expected_return"} <= set(got),
                f"`cml_mix{args}` should return a dict with risky_share, cash_share and expected_return; it returned {short(got)}.")
    return got


@check("Camille's client", concept="port.capital_market_line",
       feedback="Cash adds no volatility, so the mix's volatility is the risky share times the risky volatility.")
def client(s):
    got = mix(s, 0.06, 0.089, 0.099, 0.0453)
    x = 0.06 / 0.099
    expect.close(got["risky_share"], x, kind="closed_form", what="cml_mix(...)['risky_share']")
    expect.close(got["cash_share"], 1 - x, kind="closed_form", what="cml_mix(...)['cash_share']")
    expect.close(got["expected_return"], 0.0453 + x * (0.089 - 0.0453), kind="closed_form", what="cml_mix(...)['expected_return']")


@check("A target equal to the risky volatility is all risky", category="edge", concept="port.capital_market_line",
       feedback="At the risky portfolio's own volatility the mix holds no cash.")
def all_risky(s):
    got = mix(s, 0.12, 0.08, 0.12, 0.04)
    expect.close(got["risky_share"], 1.0, kind="closed_form", what="cml_mix(0.12, 0.08, 0.12, 0.04)['risky_share']")


@check("No borrowing", category="edge", concept="port.mean_variance",
       feedback="A volatility above the risky portfolio's needs a negative cash share, which is borrowing: raise ValueError.")
def borrowing(s):
    expect.raises(ValueError, s.fn("cml_mix"), 0.15, 0.08, 0.12, 0.04, what="cml_mix(0.15, 0.08, 0.12, 0.04)")
