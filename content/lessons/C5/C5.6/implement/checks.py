import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_sec = pd.read_csv("securities.csv")
T = sorted(_sec.loc[_sec["currency"] == "USD", "ticker"])
_px = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
R = _px[T].pct_change().iloc[1:]
WIN = R.loc[:"2026-09-30"].iloc[-252:]
_eq = pd.read_csv("equilibrium_quarterly.csv", parse_dates=["date"])
PRIOR = _eq[_eq["date"] == "2026-09-30"].set_index("ticker")["expected_return"]
MU = WIN.mean() * 252
SE = WIN.std() * math.sqrt(252) / math.sqrt(len(WIN) / 252)
COV = WIN.cov() * 252


def ref_shrink_means(mu, se, prior, tau):
    """Precision-weighted average (B4.11): (m / tau^2 + mu / s^2) / (1 / tau^2 + 1 / s^2), share by share."""
    out = {}
    for t in mu.index:
        s2 = float(se[t]) ** 2
        if s2 == 0:
            out[t] = float(mu[t])
            continue
        out[t] = (float(prior[t]) / tau ** 2 + float(mu[t]) / s2) / (1 / tau ** 2 + 1 / s2)
    return pd.Series(out)


def ref_shrink_cov(cov, lam):
    """D (rbar 11' + (1 - rbar) I) D as the target, entry by entry."""
    S = cov.to_numpy(float)
    n = len(S)
    sd = np.sqrt(np.diag(S))
    corr = [S[i, j] / (sd[i] * sd[j]) for i in range(n) for j in range(n) if i != j]
    rbar = sum(corr) / len(corr)
    target = np.diag(sd) @ (rbar * np.ones((n, n)) + (1 - rbar) * np.eye(n)) @ np.diag(sd)
    return (1 - lam) * S + lam * target


@check("shrink_means: the sleeve's posterior means on 2026-09-30", concept="stat.shrinkage",
       feedback="Each share's posterior is B m + (1 - B) mu with B = s^2 / (s^2 + tau^2): the weight on the prior grows with "
       "the standard error. Match the prior to mu by ticker, not by position.")
def means_firm(s):
    prior = PRIOR.iloc[::-1]
    got = s.call("shrink_means", MU, SE, prior, 0.02)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(MU.index),
                f"`shrink_means(mu, se, prior, 0.02)` should return a Series indexed like mu; it returned {short(got)}.")
    ref = ref_shrink_means(MU, SE, PRIOR, 0.02)
    for t in ("ABE", "KSC", "VRC", "WRH"):
        expect.close(float(got[t]), float(ref[t]), rel=1e-9, what=f"shrink_means(mu, se, prior, 0.02)['{t}']")


@check("shrink_means at its limits", category="edge", concept="opt.shrinkage_inputs",
       feedback="A vague prior (huge tau) or an exact estimate (zero standard error) leaves the means alone; a very confident "
       "prior (tiny tau) returns the prior.")
def means_limits(s):
    mu = pd.Series({"A": 0.30, "B": -0.10, "C": 0.05})
    prior = pd.Series({"C": 0.07, "B": 0.06, "A": 0.08})
    se = pd.Series({"A": 0.25, "B": 0.40, "C": 0.15})
    got = s.call("shrink_means", mu, se, prior, 1e6)
    expect.seq_close(list(got.reindex(mu.index)), list(mu), tol=1e-9, what="shrink_means(mu, se, prior, 1e6)")
    got = s.call("shrink_means", mu, pd.Series({"A": 0.0, "B": 0.0, "C": 0.0}), prior, 0.02)
    expect.seq_close(list(got.reindex(mu.index)), list(mu), tol=1e-12, what="shrink_means(mu, zero standard errors, prior, 0.02)")
    got = s.call("shrink_means", mu, se, prior, 1e-6)
    expect.seq_close(list(got.reindex(mu.index)), [0.08, 0.06, 0.07], tol=1e-9, what="shrink_means(mu, se, prior, 1e-6)")


@check("shrink_covariance: the constant-correlation mix on 2026-09-30", concept="opt.shrinkage_inputs",
       feedback="The target keeps every variance and sets every correlation to the mean of the off-diagonal correlations; "
       "the result is (1 - lambda) cov + lambda F, labelled like cov.")
def cov_firm(s):
    got = s.call("shrink_covariance", COV, 0.5)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(COV.index) and list(got.columns) == list(COV.columns),
                f"`shrink_covariance(cov, 0.5)` should return a DataFrame with cov's labels in cov's order; it returned {short(got)}.")
    ref = ref_shrink_cov(COV, 0.5)
    err = np.abs(got.to_numpy(float) - ref).max()
    expect.true(err <= 1e-12, f"`shrink_covariance(cov, 0.5)` differs from (1 - 0.5) cov + 0.5 F by up to {err:.2e}.")
    expect.true(np.allclose(np.diag(got.to_numpy(float)), np.diag(COV.to_numpy()), rtol=1e-12, atol=0),
                "The shrunk matrix should keep every variance: the target's diagonal is the sample variances.")


@check("shrink_covariance at 0 and 1, in any order", category="edge", concept="opt.shrinkage_inputs",
       feedback="At intensity 0 the matrix is unchanged; at 1 it is the target itself. Work with the labels the matrix comes "
       "with: a matrix in another order must come back in that order.")
def cov_limits(s):
    cov = COV.iloc[::-1, ::-1]
    got0 = s.call("shrink_covariance", cov, 0.0)
    expect.true(list(got0.index) == list(cov.index) and np.allclose(got0.to_numpy(float), cov.to_numpy(), rtol=1e-12, atol=0),
                "`shrink_covariance(cov_reversed, 0.0)` should return the matrix unchanged, in its own order.")
    got1 = s.call("shrink_covariance", cov, 1.0)
    ref = ref_shrink_cov(cov, 1.0)
    expect.true(np.abs(got1.to_numpy(float) - ref).max() <= 1e-12,
                "`shrink_covariance(cov_reversed, 1.0)` should be the constant-correlation target.")
    expect.true(np.linalg.eigvalsh(got1.to_numpy(float)).min() > 0, "The target should be positive definite here.")


@check("Inputs are left unchanged", category="quality", concept="opt.shrinkage_inputs",
       feedback="Build new objects; never edit the caller's Series or DataFrame in place.")
def no_mutation(s):
    s.expect_no_mutation("shrink_covariance", COV.copy(), 0.5)
    s.expect_no_mutation("shrink_means", MU.copy(), SE.copy(), PRIOR.copy(), 0.02)


def means_optimiser(mu, cov):
    return mu.copy()


@check("bootstrap_weights: one row per resample, columns as given", concept="opt.resampling",
       feedback="Return a DataFrame with one row per resample, numbered from 0, and one column per asset in the returns' "
       "column order.")
def boot_shape(s):
    small = WIN[["PNF", "ABE", "KSC"]]
    got = s.call("bootstrap_weights", small, means_optimiser, 7, np.random.default_rng(20261201))
    expect.true(isinstance(got, pd.DataFrame), f"`bootstrap_weights(...)` should return a DataFrame; it returned {short(got)}.")
    expect.equal(list(got.columns), ["PNF", "ABE", "KSC"], what="list(bootstrap_weights(...).columns)")
    expect.equal(list(got.index), list(range(7)), what="list(bootstrap_weights(..., 7, rng).index)")


@check("Days are drawn whole", concept="stat.bootstrap",
       feedback="Each resample draws whole rows: every asset's return from the same day stays together. Resampling each column "
       "on its own destroys the correlations that the covariance matrix is made of.")
def whole_rows(s):
    a = WIN["PNF"]
    twins = pd.DataFrame({"X": a.to_numpy(), "Y": a.to_numpy() * 2.0}, index=WIN.index)

    def correlation(mu, cov):
        r = cov.loc["X", "Y"] / math.sqrt(cov.loc["X", "X"] * cov.loc["Y", "Y"])
        return pd.Series({"X": r, "Y": r})
    got = s.call("bootstrap_weights", twins, correlation, 20, np.random.default_rng(5))
    expect.true(np.allclose(got.to_numpy(float), 1.0, atol=1e-9),
                "Two assets whose returns are exact multiples of each other should be perfectly correlated in every resample; "
                f"your resamples gave correlations as low as {np.nanmin(got.to_numpy(float)):.3f}.")


@check("The bootstrap's averages are what it must give", category="numerical", concept="stat.bootstrap",
       feedback="Resample with replacement, as many days as the data has, and re-estimate with mean x 252 and the sample "
       "covariance x 252. On average the resampled means equal the original means, and the resampled variances equal the "
       "original variances computed with ddof=0.")
def boot_expectations(s):
    small = WIN[["PNF", "ABE", "KSC"]]
    n, B = len(small), 400
    got = s.call("bootstrap_weights", small, means_optimiser, B, np.random.default_rng(20261130))
    for t in small.columns:
        x = small[t].to_numpy()
        expect.estimate(float(got[t].mean()), 252 * x.mean(), 252 * x.std() / math.sqrt(n) / math.sqrt(B),
                        what=f"the average resampled mean of {t}")

    def variances(mu, cov):
        return pd.Series(np.diag(cov.to_numpy(float)), index=cov.columns)
    got = s.call("bootstrap_weights", small, variances, B, np.random.default_rng(20261129))
    for t in small.columns:
        x = small[t].to_numpy()
        d = x - x.mean()
        m2, m4 = (d ** 2).mean(), (d ** 4).mean()
        expect.estimate(float(got[t].mean()), 252 * m2, 252 * math.sqrt((m4 - m2 ** 2) / n) / math.sqrt(B),
                        what=f"the average resampled annual variance of {t}")


@check("bootstrap_weights is reproducible and draws only from rng", category="quality", concept="se.reproducibility",
       feedback="Take rng as the only source of randomness: the same seed must give the same resamples, another seed "
       "different ones, and nothing may come from np.random's global functions.")
def boot_rng(s):
    small = WIN[["PNF", "ABE"]]
    s.expect_reproducible("bootstrap_weights", small, means_optimiser, 5)
    expect.true(not s.uses_global_random(within="bootstrap_weights"),
                "`bootstrap_weights` draws from np.random's global state; draw from the rng it is given.")


@check("turnover counts shares on one side only", concept="port.estimation_error",
       feedback="A share bought from nothing or sold to nothing is turnover too: subtract with fill_value=0, or reindex both "
       "Series to the union of tickers with zeros.")
def turnover_check(s):
    old = pd.Series({"ABE": 0.10, "KSC": 0.10, "LDR": 0.10, "PNF": 0.70})
    new = pd.Series({"PNF": 0.65, "CGP": 0.10, "KSC": 0.05, "ABE": 0.20})
    got = s.call("turnover", old, new)
    expect.is_type(got, (float, np.floating), what="turnover(old, new)")
    expect.close(got, 0.05 + 0.10 + 0.05 + 0.10 + 0.10, tol=1e-12, what="turnover(old, new)")
    expect.close(s.call("turnover", old, old.iloc[::-1]), 0.0, tol=1e-15, what="turnover(old, old in another order)")
