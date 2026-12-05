import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

CORVID = pd.read_csv("corvid_nav.csv", parse_dates=["date"]).set_index("date")["nav"].pct_change()
MARKET = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
RF = _c[(_c["currency"] == "USD") & (_c["tenor"] == "3M")].set_index("date")["yield"] / 252
KEYS = {"outperformance", "alpha", "alpha_se", "beta", "market_part"}
FIELDS = {"outperformance": "number", "alpha": "number", "alpha_se": "number", "alpha_t": "number", "beta": "number",
          "beta_se": "number", "market_part": "number", "verdict": ("skill", "market exposure", "cannot tell"),
          "explanation": "text"}


def reference(fund, market, rf):
    """Closed forms for one regressor, and White's variances as sums of squared influence weights."""
    data = pd.DataFrame({"p": fund, "m": market, "f": rf}).dropna()
    y, x = (data["p"] - data["f"]).to_numpy(), (data["m"] - data["f"]).to_numpy()
    n, xb = len(y), x.mean()
    sxx = ((x - xb) ** 2).sum()
    b = ((x - xb) * (y - y.mean())).sum() / sxx
    a = y.mean() - b * xb
    e = y - a - b * x
    w_a, w_b = 1 / n - xb * (x - xb) / sxx, (x - xb) / sxx
    classical_a = math.sqrt(e @ e / (n - 2) * (1 / n + xb ** 2 / sxx))
    return {"outperformance": 252 * (data["p"] - data["m"]).mean(), "alpha": 252 * a,
            "alpha_se": 252 * math.sqrt((w_a ** 2 * e ** 2).sum()), "beta": b,
            "beta_se": math.sqrt((w_b ** 2 * e ** 2).sum()), "market_part": (b - 1) * 252 * xb,
            "classical_alpha_se": 252 * classical_a, "raw_alpha": 252 * np.polyfit(data["m"], data["p"], 1)[1]}


REF = reference(CORVID, MARKET, RF)


def simulated(seed, n=700, beta=0.6, alpha=0.05, rf_level=0.03, premium=0.0025, rf_noise=0.00001):
    """A fund with known alpha and beta; residuals widen sharply on days the market moves far from its mean."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2018-01-02", periods=n)
    rf = pd.Series(rf_level / 252 + rng.normal(0, 1, n) * rf_noise, index=dates)
    x = premium + rng.normal(0, 0.006, n)
    noise = rng.normal(0, 1, n) * (0.002 + (0.9 * np.abs(x) / 0.006) ** 2 * 0.004)
    fund = rf + alpha / 252 + beta * x + noise
    return pd.Series(fund, index=dates), rf + x, rf


def split(s, fund, market, rf, label):
    got = s.call("attribute_outperformance", fund, market, rf)
    expect.true(isinstance(got, dict) and KEYS <= set(got),
                f"`attribute_outperformance({label})` should return a dict with at least {sorted(KEYS)}, but it returned {short(got)}.")
    return got


def agree(s, fund, market, rf, label, keys=("outperformance", "alpha", "alpha_se", "beta", "market_part")):
    got, ref = split(s, fund, market, rf, label), reference(fund, market, rf)
    for key in keys:
        expect.close(got[key], ref[key], kind="numerical", what=f'attribute_outperformance({label})["{key}"]')
    return got, ref


@check("Corvid's split", concept="port.alpha",
       feedback="On the dates Corvid, the index and the risk-free rate share: the average daily difference times 252, the "
       "CAPM regression of excess returns for alpha and beta, White's standard error, and (beta - 1) times 252 times the "
       "market's average excess return.")
def corvid(s):
    agree(s, CORVID, MARKET, RF, "corvid, market, rf")


@check("The split adds up, exactly", category="numerical", concept="port.capm",
       feedback="Least-squares residuals average zero, so the average excess return equals a + beta times the market's "
       "average excess return, and outperformance = alpha + market_part to rounding error. If yours does not add up, "
       "the pieces were computed on different days or from different returns.")
def adds_up(s):
    for label, args in (("corvid, market, rf", (CORVID, MARKET, RF)), ("a simulated fund", simulated(20261211)[:3])):
        got = split(s, *args, label)
        expect.true(abs(got["outperformance"] - got["alpha"] - got["market_part"]) < 1e-9,
                    f'For {label}, outperformance ({got["outperformance"]:.6f}) should equal alpha + market_part '
                    f'({got["alpha"] + got["market_part"]:.6f}).')


@check("FINDINGS for Corvid", concept="port.beta_estimation",
       feedback="Every figure in FINDINGS must reproduce from Corvid's NAV returns, the index and the USD risk-free rate: "
       "alpha_t is alpha over its White standard error, and beta_se is White's standard error of the slope.")
def findings(s):
    found = s.findings(FIELDS)
    for key in ("outperformance", "alpha", "alpha_se", "beta", "beta_se", "market_part"):
        expect.close(found[key], REF[key], kind="numerical", what=f'FINDINGS["{key}"]')
    expect.close(found["alpha_t"], REF["alpha"] / REF["alpha_se"], kind="numerical", what='FINDINGS["alpha_t"]')


@check("The verdict follows from the split", concept="port.capm",
       feedback="Compare the market part with the outperformance, and alpha with its standard error. When market exposure "
       "accounts for the whole lead and alpha sits well inside its own noise, what is the 4% made of?")
def verdict(s):
    found = s.findings(FIELDS)
    expect.true(found["verdict"] == "market exposure",
                f'`FINDINGS["verdict"]` is {found["verdict"]!r}. The market part is {REF["market_part"]:.4f} of an '
                f'outperformance of {REF["outperformance"]:.4f}, and alpha is {REF["alpha"]:.4f} with a standard error of '
                f'{REF["alpha_se"]:.4f}.')


@check("Nothing passed in is changed", category="quality", concept="stat.coefficient_inference",
       feedback="Join the three series into a new table; never subtract the risk-free rate in place or drop the caller's rows.")
def no_mutation(s):
    s.expect_no_mutation("attribute_outperformance", CORVID.copy(), MARKET.copy(), RF.copy())


@check("Hidden check", hidden=True, category="correctness", concept="port.beta_estimation",
       feedback="A hidden check runs your tool on simulated funds with a known alpha and beta whose three series start, end "
       "and have gaps on different days. Your figures did not match the regression on the dates all three share.")
def simulated_funds(s):
    for seed, beta, alpha in ((20261212, 0.6, 0.05), (20261213, 1.3, -0.02)):
        fund, market, rf = simulated(seed, beta=beta, alpha=alpha, rf_noise=0.0)
        fund = fund.iloc[15:].copy()
        fund.iloc[[40, 41, 300]] = np.nan
        market = market.iloc[:-20].copy()
        rf = rf.drop(rf.index[[100, 400]])
        agree(s, fund, market, rf, "a simulated fund", keys=("outperformance", "beta"))


@check("Hidden check", hidden=True, category="correctness", concept="port.alpha",
       feedback="A hidden check uses a fund with a beta of 2 and a high risk-free rate. Your alpha matches a regression of "
       "raw returns, whose intercept includes (1 - beta) times the risk-free rate. Jensen's alpha comes from excess "
       "returns on both sides.")
def excess_returns(s):
    fund, market, rf = simulated(20261214, beta=2.0, alpha=0.01, rf_level=0.09)
    got, ref = split(s, fund, market, rf, "a fund with beta 2"), reference(fund, market, rf)
    expect.close(got["alpha"], ref["alpha"], kind="numerical", what="alpha for a fund with beta 2")


@check("Hidden check", hidden=True, category="numerical", concept="stat.heteroscedasticity",
       feedback="A hidden check uses a fund whose residuals are far larger on days the market moves a lot. Your alpha_se "
       "matches the classical formula, which assumes one residual variance for every day; the brief asks for White's.")
def white(s):
    fund, market, rf = simulated(20261210)
    got, ref = split(s, fund, market, rf, "a heteroscedastic fund"), reference(fund, market, rf)
    expect.true(abs(ref["alpha_se"] / ref["classical_alpha_se"] - 1) > 0.15, "internal: the simulation should separate the two")
    expect.close(got["alpha_se"], ref["alpha_se"], kind="numerical", what="alpha_se for a heteroscedastic fund")
