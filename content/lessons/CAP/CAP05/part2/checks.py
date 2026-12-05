import json
import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

BOOK = json.load(open("cap05_book.json", encoding="utf-8"))
MARKET = json.load(open("cap05_market.json", encoding="utf-8"))
RETURNS = pd.read_csv("cap05_factor_returns.csv", index_col="date")
FACTORS = ("equity", "rates", "credit", "usd_gbp", "volatility", "gold", "real_estate")


@check("Pairwise covariance is robust, labelled and diagnostic", concept="stat.robust_covariance",
       feedback="Winsorise each column on its own observed values at the requested quantiles, then estimate each sample "
       "covariance on the common rows for that pair. Return the repair evidence and the counts beside the matrix.")
def covariance(s):
    got = s.call("robust_covariance", RETURNS, 0.025, 30)
    required = {"covariance", "repaired", "complete_rows", "minimum_pair_count", "min_eigen_before", "min_eigen_after"}
    expect.true(isinstance(got, dict) and required <= got.keys(),
                f"`robust_covariance` should have {sorted(required)}; it returned {short(got)}.")
    expect.equal(got["complete_rows"], int(RETURNS.dropna().shape[0]), what='result["complete_rows"]')
    expect.true(got["minimum_pair_count"] >= 30, "Every pair should satisfy the declared sample bound.")
    cov = got["covariance"]
    expect.true(isinstance(cov, pd.DataFrame) and list(cov.index) == list(RETURNS.columns) and list(cov.columns) == list(RETURNS.columns),
                f"The covariance labels should match the factor columns; got {short(cov)}.")
    expect.true(np.linalg.eigvalsh(cov.to_numpy()).min() >= -1e-10, "The returned covariance is not positive semidefinite.")
    expect.close(got["min_eigen_after"], float(np.linalg.eigvalsh(cov.to_numpy()).min()), rel=1e-7, tol=1e-14,
                 what="minimum eigenvalue after repair")


@check("The covariance calculation survives mixed histories and does not mutate them", category="quality",
       concept="stat.robust_covariance", feedback="Copy the return panel before winsorisation and never fill missing values "
       "with zero. Different factors can use different dates as long as every reported pair has the required observations.")
def gaps(s):
    x = RETURNS.copy()
    s.expect_no_mutation("robust_covariance", x, 0.025, 30)
    short = pd.DataFrame({"a": [0.01, np.nan, -0.02, 0.03], "b": [0.02, 0.03, np.nan, -0.01]})
    expect.raises(ValueError, s.fn("robust_covariance"), short, 0.025, 3)


@check("Historical VaR and ES are the lower tail of the calculated P&L", concept="risk.historical_var",
       feedback="P&L is money gained; historical VaR and ES are positive losses. Take the (1-confidence) P&L quantile, "
       "then average P&L at or below that quantile.")
def historical(s):
    priced = s.call("price_book", BOOK, MARKET)
    linear = priced[list(FACTORS)].sum()
    pnl = s.call("portfolio_pnl", linear, float(priced["quadratic_equity"].sum()), RETURNS)
    got = s.call("historical_var_es", pnl, 0.99)
    q = float(np.quantile(pnl, 0.01))
    expect.close(got["var"], -q, rel=1e-10, what="historical VaR")
    expect.close(got["es"], float(-pnl[pnl <= q].mean()), rel=1e-10, what="historical ES")
    expect.true(set(got) == {"var", "es"}, f"`historical_var_es` has unexpected keys: {short(got)}")


@check("The three fixture methods have independently checked figures", category="numerical",
       concept="risk.expected_shortfall", feedback="Use the same marked loadings and repaired covariance. The zero-mean normal "
       "closed form is delta normal; Monte Carlo also contains the option's quadratic equity term.")
def fixture_figures(s):
    got = s.call("risk_methods", BOOK, MARKET, RETURNS, 0.99, 100_000, np.random.default_rng(20261205), 5)
    expect.close(got["portfolio_value"], 84_891_317.647_013, rel=1e-8, what='risk_methods(... )["portfolio_value"]')
    expect.equal(got["complete_rows"], 314, what='risk_methods(... )["complete_rows"]')
    pairs = {
        ("historical", "var"): 1_903_119.120_416,
        ("historical", "es"): 2_456_441.341_274,
        ("parametric", "var"): 1_378_422.786_196,
        ("parametric", "es"): 1_579_210.079_633,
        ("monte_carlo", "var"): 1_536_538.072_378,
        ("monte_carlo", "es"): 2_029_945.571_737,
    }
    for (method, metric), want in pairs.items():
        expect.close(got[method][metric], want, rel=2e-7, what=f'risk_methods(... )["{method}"]["{metric}"]')


@check("Delta-normal variance and ES scale with the stated horizon", concept="risk.var_scaling",
       feedback="Variance scales with horizon and money volatility with its square root. This method has zero mean and uses "
       "the normal ES identity, which differs from simply returning the VaR.")
def parametric(s):
    linear = pd.Series({"equity": 2_000_000.0, "rates": -1_000_000.0})
    cov = pd.DataFrame([[0.01 ** 2, 0.0], [0.0, 0.002 ** 2]],
                       index=linear.index, columns=linear.index)
    got = s.call("parametric_var_es", linear, cov, 0.99, 4)
    sigma = float(math.sqrt(linear @ cov @ linear) * 2)
    expect.close(got["var"], stats.norm.ppf(0.99) * sigma, rel=1e-12, what="parametric VaR at four days")
    expect.close(got["es"], stats.norm.pdf(stats.norm.ppf(0.99)) / 0.01 * sigma, rel=1e-12,
                 what="parametric ES at four days")


@check("Monte Carlo is reproducible, has the $t$ tail and does not use global random state",
       concept="stat.copula_simulation", feedback="Pass rng into every draw. One normal vector and one chi-square draw form "
       "each scenario; scale the t draw to the supplied covariance before matching the linear and quadratic P&L.")
def stochastic(s):
    linear = pd.Series({"equity": 100.0})
    cov = pd.DataFrame([[0.01]], index=linear.index, columns=linear.index)
    args = (linear, 0.0, cov, 0.99, 2_000)
    s.expect_reproducible("monte_carlo_var_es", *args)
    expect.true(not s.uses_global_random(within="monte_carlo_var_es"),
                "Monte Carlo draws from global random state instead of rng.")
    got = s.call("monte_carlo_var_es", *args, np.random.default_rng(20261252), 5, 1)
    expect.true(math.isfinite(got["var"]) and math.isfinite(got["es"]), "Monte Carlo returned a non-finite risk figure.")


@check("Hidden check", hidden=True, category="edge", concept="la.nearest_psd",
       feedback="A hidden pairwise matrix has a small negative eigenvalue. Clip only eigenvalues below zero to 1e-12, "
       "rebuild symmetrically and report the before and after eigenvalues.")
def repair(s):
    frame = pd.DataFrame(np.c_[
        np.tile([0.0, 0.1, -0.1, 0.2, -0.2], 30),
        np.tile([0.0, 0.1, -0.1, 0.2, -0.2], 30),
        np.tile([0.0, -0.1, 0.1, -0.2, 0.2], 30),
    ], columns=["a", "b", "c"])
    frame.iloc[::2, 1] = np.nan
    frame.iloc[1::3, 2] = np.nan
    got = s.call("robust_covariance", frame, 0.0, 20)
    matrix = got["covariance"].to_numpy()
    expect.true(np.linalg.eigvalsh(matrix).min() >= 0, "The hidden covariance still has a negative eigenvalue.")
    expect.equal(got["repaired"], bool(got["min_eigen_before"] < 0), what='hidden result["repaired"]')


@check("Hidden check", hidden=True, category="numerical", concept="stat.tail_dependence",
       feedback="For a hidden one-factor Student t model, covariance is its calibrated variance and VaR follows the t(5) "
       "quantile after the sqrt((nu-2)/nu) scale. Other degrees of freedom and wider quadratics must not be hard-coded.")
def t_tail(s):
    linear = pd.Series({"equity": 1.0})
    covariance = pd.DataFrame([[0.02 ** 2]], index=linear.index, columns=linear.index)
    nu, n = 5, 400_000
    got = s.call("monte_carlo_var_es", linear, 0.0, covariance, 0.99, n,
                 np.random.default_rng(20261291), nu, 1)
    quantile = stats.t.ppf(0.01, nu)
    scale = 0.02 * math.sqrt((nu - 2) / nu)
    truth = -scale * quantile
    density = stats.t.pdf(quantile, nu) / scale
    se = math.sqrt(0.01 * 0.99 / n) / density
    expect.estimate(got["var"], truth, se, what="the one-factor Monte Carlo Student t VaR")


@check("Hidden check: singular PSD covariance is simulated without failing Cholesky",
       hidden=True, category="edge", concept="la.nearest_psd",
       feedback="A semidefinite covariance remains a valid model; use an eigenvalue factor when Cholesky cannot "
                "factor a zero-eigenvalue matrix.")
def singular_covariance(s):
    linear = pd.Series({"a": 1.0, "b": 1.0})
    covariance = pd.DataFrame([[0.01, 0.01], [0.01, 0.01]], index=linear.index, columns=linear.index)
    got = s.call("monte_carlo_var_es", linear, 0.0, covariance, 0.95, 2_000,
                 np.random.default_rng(20261298), 5, 1)
    expect.true(math.isfinite(got["var"]) and math.isfinite(got["es"]),
                "A singular PSD covariance should still produce finite simulation figures.")
