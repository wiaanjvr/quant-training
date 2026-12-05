import sqlite3

import numpy as np
import pandas as pd
from scipy import stats

LANDMARK, LAST_DAY = pd.Timestamp("2023-06-30"), pd.Timestamp("2026-10-30")


def partial_likelihood(coef, durations, events, X):
    """Breslow log partial likelihood, its gradient and its Hessian."""
    eta = X @ coef
    weight = np.exp(eta - eta.max())        # a common factor cancels within each risk set
    loglik, grad, hess = 0.0, np.zeros(len(coef)), np.zeros((len(coef), len(coef)))
    for t in np.unique(durations[events]):
        risk = durations >= t
        leaving = (durations == t) & events
        exits = leaving.sum()
        w, Xr = weight[risk], X[risk]
        total = w.sum()
        mean = w @ Xr / total
        second = (Xr * w[:, None]).T @ Xr / total
        loglik += eta[leaving].sum() - exits * (np.log(total) + eta.max())
        grad += X[leaving].sum(axis=0) - exits * mean
        hess -= exits * (second - np.outer(mean, mean))
    return loglik, grad, hess


def cox_fit(durations, events, covariates):
    """Cox proportional hazards by Newton's method on the Breslow partial likelihood."""
    durations = np.asarray(durations, dtype=float)
    events = np.asarray(events).astype(bool)
    X = np.asarray(covariates, dtype=float).reshape(len(durations), -1)
    coef = np.zeros(X.shape[1])
    loglik, grad, hess = partial_likelihood(coef, durations, events, X)
    for _ in range(100):
        step = -np.linalg.solve(hess, grad)
        scale = 1.0
        while True:
            trial = partial_likelihood(coef + scale * step, durations, events, X)
            if np.isfinite(trial[0]) and trial[0] >= loglik - 1e-12:
                break
            scale /= 2
        coef = coef + scale * step
        loglik, grad, hess = trial
        if np.max(np.abs(scale * step)) < 1e-12:
            break
    se = np.sqrt(np.diag(np.linalg.inv(-hess)))
    return {"coef": coef, "se": se, "hazard_ratio": np.exp(coef), "loglik": float(loglik)}


def loss_flags(filings, when):
    known = filings[filings["published_on"] <= when]
    latest = known.sort_values(["company_id", "period_end", "published_on"]).groupby("company_id").tail(1)
    return latest.set_index("company_id")["net_income_m"] < 0


with sqlite3.connect("screening.db") as con:
    companies = pd.read_sql("SELECT * FROM companies", con, parse_dates=["listed_on", "delisted_on"])
    filings = pd.read_sql("SELECT * FROM filings", con, parse_dates=["period_end", "published_on"])
    prices = pd.read_sql("SELECT * FROM prices", con, parse_dates=["date"])

cohort = companies[(companies["listed_on"] <= LANDMARK)
                   & (companies["delisted_on"].isna() | (companies["delisted_on"] > LANDMARK))].copy()
cohort["loss"] = cohort["company_id"].map(loss_flags(filings, LANDMARK)).fillna(False).astype(float)
now = prices[prices["date"] <= LANDMARK].sort_values("date").groupby("company_id")["close"].last()
before = prices[prices["date"] <= LANDMARK - pd.Timedelta(days=365)].sort_values("date").groupby("company_id")["close"].last()
cohort["price_change"] = cohort["company_id"].map(now / before - 1)
cohort = cohort.dropna(subset=["price_change"])

years = ((cohort["delisted_on"].fillna(LAST_DAY) - LANDMARK).dt.days / 365.25).to_numpy()
delisted = cohort["delisted_on"].notna().to_numpy()
alone = cox_fit(years, delisted, cohort["loss"].to_numpy())
both = cox_fit(years, delisted, np.column_stack([cohort["loss"], np.log1p(cohort["price_change"])]))
lr = 2 * (both["loglik"] - alone["loglik"])
FINDINGS = {
    "n_companies": len(cohort),
    "hr_loss_alone": float(alone["hazard_ratio"][0]),
    "hr_loss_adjusted": float(both["hazard_ratio"][0]),
    "coef_price": float(both["coef"][1]),
    "se_price": float(both["se"][1]),
    "hr_halving": float(np.exp(both["coef"][1] * np.log(0.5))),
    "lr_price": float(lr),
    "p_price": float(stats.chi2.sf(lr, 1)),
    "interpretation": "Both a reported loss and a falling share price are associated with a much higher delisting hazard, "
                      "partly overlapping; they flag risk, they do not show cause, and takeovers are mixed in with failures.",
}
print(FINDINGS)
