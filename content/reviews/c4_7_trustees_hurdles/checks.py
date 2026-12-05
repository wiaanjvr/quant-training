from qcheck import check, expect, short

BETAS = {"BWS": 1.37, "FLM": 0.76, "HBR": 1.03, "TRS": 1.61, "GLDX": -0.20}
FORECASTS = {"BWS": 0.121, "FLM": 0.087, "HBR": 0.092, "TRS": 0.118, "GLDX": 0.035}


def as_dict(s, name, *args, label):
    got = s.call(name, *args)
    expect.true(isinstance(got, dict) and set(got) == set(BETAS),
                f"`{name}({label})` should return a dict with one entry per ticker {sorted(BETAS)}, but it returned {short(got)}.")
    return got


@check("The hurdle for each share", concept="port.capm",
       feedback="The CAPM's required return is the risk-free rate plus beta times the equity risk premium.")
def hurdle_values(s):
    got = as_dict(s, "hurdles", BETAS, 0.041, 0.055, label="betas, 0.041, 0.055")
    for ticker, beta in BETAS.items():
        expect.close(got[ticker], 0.041 + beta * 0.055, kind="closed_form", what=f'hurdles(betas, 0.041, 0.055)["{ticker}"]')


@check("A negative beta's hurdle is below the risk-free rate", category="edge", concept="port.security_market_line",
       feedback="The security market line continues below beta = 0: a share that moves against the market requires less than cash.")
def negative_beta(s):
    got = as_dict(s, "hurdles", BETAS, 0.041, 0.055, label="betas, 0.041, 0.055")
    expect.close(got["GLDX"], 0.041 - 0.2 * 0.055, kind="closed_form", what='hurdles(betas, 0.041, 0.055)["GLDX"]')


@check("Above or below the line", concept="port.security_market_line",
       feedback="The forecast minus the hurdle: positive when the forecast plots above the security market line.")
def excess_values(s):
    got = as_dict(s, "excess_over_hurdle", FORECASTS, BETAS, 0.041, 0.055, label="forecasts, betas, 0.041, 0.055")
    for ticker, beta in BETAS.items():
        expect.close(got[ticker], FORECASTS[ticker] - 0.041 - beta * 0.055, kind="closed_form",
                     what=f'excess_over_hurdle(forecasts, betas, 0.041, 0.055)["{ticker}"]')


@check("Other rates and premia", category="edge", concept="port.capm",
       feedback="Use the risk-free rate and premium you are given; nothing about 4.1% or 5.5% may be written into the function.")
def other_inputs(s):
    got = as_dict(s, "hurdles", BETAS, 0.02, 0.04, label="betas, 0.02, 0.04")
    expect.close(got["TRS"], 0.02 + 1.61 * 0.04, kind="closed_form", what='hurdles(betas, 0.02, 0.04)["TRS"]')


@check("The trustees' dicts are not changed", category="quality", concept="port.capm",
       feedback="Build new dicts; never write the answers into the dicts you are given.")
def unchanged(s):
    s.expect_no_mutation("excess_over_hurdle", dict(FORECASTS), dict(BETAS), 0.041, 0.055)
