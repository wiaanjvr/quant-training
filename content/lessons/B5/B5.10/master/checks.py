import sqlite3

import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect, short

L, END = pd.Timestamp("2023-06-30"), pd.Timestamp("2026-10-30")
with sqlite3.connect("screening.db") as _con:
    _c = pd.read_sql("SELECT * FROM companies", _con, parse_dates=["listed_on", "delisted_on"])
    _f = pd.read_sql("SELECT company_id, period_end, published_on, net_income_m FROM filings", _con, parse_dates=["period_end", "published_on"])
    _p = pd.read_sql("SELECT * FROM prices", _con, parse_dates=["date"])
FIELDS = {"n_companies": "number", "hr_loss_alone": "number", "hr_loss_adjusted": "number", "coef_price": "number",
          "se_price": "number", "hr_halving": "number", "lr_price": "number", "p_price": "number", "interpretation": "text"}


def nll(b, t, e, X):
    eta = X @ b
    out = 0.0
    for u in np.unique(t[e]):
        r = t >= u
        dd = (t == u) & e
        out -= eta[dd].sum() - dd.sum() * np.logaddexp.reduce(eta[r])
    return out


def reference(t, e, X):
    """Independent route: BFGS then Nelder-Mead on the negative log partial likelihood (log-sum-exp over each risk set),
    and the observed information by central differences of that objective."""
    t, e = np.asarray(t, float), np.asarray(e).astype(bool)
    X = np.asarray(X, float).reshape(len(t), -1)
    r = optimize.minimize(nll, np.zeros(X.shape[1]), args=(t, e, X), method="BFGS", options={"gtol": 1e-10})
    r = optimize.minimize(nll, r.x, args=(t, e, X), method="Nelder-Mead", options={"xatol": 1e-11, "fatol": 1e-13, "maxiter": 20000})
    b = r.x
    k = len(b)
    h = 1e-4
    H = np.zeros((k, k))
    for i in range(k):
        for j in range(k):
            ei, ej = np.eye(k)[i] * h, np.eye(k)[j] * h
            H[i, j] = (nll(b + ei + ej, t, e, X) - nll(b + ei - ej, t, e, X) - nll(b - ei + ej, t, e, X) + nll(b - ei - ej, t, e, X)) / (4 * h * h)
    return {"coef": b, "se": np.sqrt(np.diag(np.linalg.inv(H))), "loglik": -r.fun}


def simulated(seed, n=600, ties=False):
    rng = np.random.default_rng(seed)
    X = np.column_stack([rng.integers(0, 2, n), rng.normal(0, 1, n)])
    t = rng.exponential(1 / (0.3 * np.exp(X @ np.array([0.8, -0.5]))))
    c = rng.uniform(0, 5, n)
    d = np.minimum(t, c)
    if ties:
        d = np.ceil(d * 4) / 4        # quarterly reporting: many tied times
    return d, t <= c, X


def fitted(s, args, label):
    got = s.call("cox_fit", *args)
    expect.true(isinstance(got, dict) and {"coef", "se", "hazard_ratio", "loglik"} <= set(got),
                f"`cox_fit({label})` should return a dict with \"coef\", \"se\", \"hazard_ratio\" and \"loglik\", but it returned {short(got)}.")
    return got


def agree(got, want, label):
    coef = np.atleast_1d(np.asarray(got["coef"], float))
    expect.true(coef.shape == want["coef"].shape, f'`cox_fit({label})["coef"]` should hold {len(want["coef"])} coefficients.')
    for i in range(len(coef)):
        expect.close(coef[i], want["coef"][i], tol=2e-6, what=f'cox_fit({label})["coef"][{i}]')
        expect.close(np.atleast_1d(got["hazard_ratio"])[i], np.exp(coef[i]), rel=1e-9, what=f'cox_fit({label})["hazard_ratio"][{i}]')
    expect.close(got["loglik"], want["loglik"], tol=1e-7, what=f'cox_fit({label})["loglik"]')


def cohort():
    a = _c[(_c.listed_on <= L) & (_c.delisted_on.isna() | (_c.delisted_on > L))].copy()
    known = _f[_f.published_on <= L]
    last_period = known.groupby("company_id")["period_end"].transform("max")
    rows = known[known.period_end == last_period]
    rows = rows[rows.published_on == rows.groupby("company_id")["published_on"].transform("max")]
    a["loss"] = a.company_id.map(rows.set_index("company_id")["net_income_m"].lt(0)).fillna(False).astype(float)
    now = _p[_p.date <= L].sort_values("date").groupby("company_id")["close"].last()
    then = _p[_p.date <= L - pd.Timedelta(days=365)].sort_values("date").groupby("company_id")["close"].last()
    a["change"] = a.company_id.map(now / then - 1)
    a = a.dropna(subset=["change"])
    return ((a.delisted_on.fillna(END) - L).dt.days / 365.25).to_numpy(), a.delisted_on.notna().to_numpy(), a


@check("Simulated lives with known effects", concept="stat.cox_model",
       feedback="At each distinct event time, add the leaving companies' linear predictors and subtract the number leaving "
       "times the log of the sum of exp(linear predictor) over everyone at risk; maximise that over the coefficients.")
def simulated_fit(s):
    t, e, X = simulated(20261285)
    agree(fitted(s, (t, e, X), "600 simulated lives, two covariates"), reference(t, e, X), "600 simulated lives, two covariates")


@check("Tied event times, Breslow's way", concept="stat.censoring",
       feedback="With several companies leaving at the same time, Breslow's rule counts each against the same full risk "
       "set: the sum of their linear predictors, minus their number times the log of the risk set's total.")
def tied(s):
    t, e, X = simulated(20261286, ties=True)
    agree(fitted(s, (t, e, X), "600 lives with tied times"), reference(t, e, X), "600 lives with tied times")


@check("Standard errors from the observed information", concept="stat.mle",
       feedback="Invert the negative Hessian of the log partial likelihood at the maximum and take square roots of the "
       "diagonal. An optimiser's internal inverse-Hessian approximation (BFGS's hess_inv) is not accurate enough.")
def errors(s):
    t, e, X = simulated(20261287, n=400)
    got, want = fitted(s, (t, e, X), "400 simulated lives"), reference(t, e, X)
    for i in range(2):
        expect.close(np.atleast_1d(got["se"])[i], want["se"][i], rel=1e-3, what=f'cox_fit(400 simulated lives)["se"][{i}]')


@check("One covariate, as a flat array", category="edge", concept="stat.cox_model",
       feedback="A single covariate may arrive as a one-dimensional array: treat it as one column, and return one "
       "coefficient in an array.")
def flat(s):
    t, e, X = simulated(20261288)
    agree(fitted(s, (t, e, X[:, 0]), "600 lives, one flat covariate"), reference(t, e, X[:, :1]), "600 lives, one flat covariate")


@check("FINDINGS: the loss and the price", concept="stat.coefficient_inference",
       feedback="The cohort keeps companies with a twelve-month price change on the landmark. Fit the loss flag alone and "
       "with the log of one plus the price change; a halving's hazard ratio is exp(coef x log 0.5); the likelihood-ratio "
       "statistic is twice the gain in log partial likelihood, on one degree of freedom.")
def findings(s):
    found = s.findings(FIELDS)
    t, e, a = cohort()
    expect.equal(int(found["n_companies"]), len(a), what='FINDINGS["n_companies"]')
    one = reference(t, e, a[["loss"]].to_numpy())
    two = reference(t, e, np.column_stack([a["loss"], np.log1p(a["change"])]))
    expect.close(found["hr_loss_alone"], np.exp(one["coef"][0]), rel=1e-5, what='FINDINGS["hr_loss_alone"]')
    expect.close(found["hr_loss_adjusted"], np.exp(two["coef"][0]), rel=1e-5, what='FINDINGS["hr_loss_adjusted"]')
    expect.close(found["coef_price"], two["coef"][1], tol=2e-6, what='FINDINGS["coef_price"]')
    expect.close(found["se_price"], two["se"][1], rel=1e-3, what='FINDINGS["se_price"]')
    expect.close(found["hr_halving"], np.exp(two["coef"][1] * np.log(0.5)), rel=1e-5, what='FINDINGS["hr_halving"]')
    lr = 2 * (two["loglik"] - one["loglik"])
    expect.close(found["lr_price"], lr, tol=1e-5, what='FINDINGS["lr_price"]')
    expect.close(found["p_price"], stats.chi2.sf(lr, 1), rel=1e-4, tol=1e-300, what='FINDINGS["p_price"]')


@check("Nothing passed in is changed", category="quality", concept="stat.cox_model",
       feedback="Work on new arrays; never sort or standardise the caller's durations or covariates in place.")
def no_mutation(s):
    t, e, X = simulated(1, n=100)
    s.expect_no_mutation("cox_fit", t.copy(), e.copy(), X.copy())


@check("Hidden check", hidden=True, category="correctness", concept="stat.cox_model",
       feedback="Rescaling a covariate should rescale its coefficient inversely and leave the fit otherwise unchanged; on a "
       "hidden case it did not. Check that the risk sets use durations >= t and that large linear predictors cannot "
       "overflow (subtract the largest before exponentiating).")
def rescaled(s):
    t, e, X = simulated(20261289)
    X = X * np.array([1.0, 40.0]) + np.array([0.0, 100.0])
    agree(fitted(s, (t, e, X), "a hidden covariate on a large scale"), reference(t, e, X), "a hidden covariate on a large scale")


@check("Hidden check", hidden=True, category="edge", concept="stat.cox_model",
       feedback="A hidden case passes the covariates as a DataFrame with named columns and the events as integers. Use "
       "their values in column order.")
def frame(s):
    t, e, X = simulated(20261290)
    df = pd.DataFrame(X, columns=["loss", "momentum"])
    agree(fitted(s, (t, e.astype(int), df), "a DataFrame of covariates"), reference(t, e, X), "a DataFrame of covariates")
