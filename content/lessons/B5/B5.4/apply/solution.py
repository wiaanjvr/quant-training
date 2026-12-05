import numpy as np
import pandas as pd
from scipy import optimize, stats


def partial_pooling(estimates, standard_errors):
    """Empirical Bayes for the normal hierarchical model: maximise the marginal likelihood of the records,
    estimate_j ~ N(mu, se_j^2 + tau^2), over mu and tau >= 0, then pool each record towards mu."""
    y = np.asarray(estimates, dtype=float)
    ses = np.asarray(standard_errors, dtype=float)

    def profile(tau):                                    # mu has a closed form for each tau
        variances = ses**2 + tau**2
        mu = np.sum(y / variances) / np.sum(1 / variances)
        return mu, -0.5 * np.sum(np.log(2 * np.pi * variances) + (y - mu) ** 2 / variances)

    upper = 10 * (y.std() + ses.max())
    best = optimize.minimize_scalar(lambda t: -profile(t)[1], bounds=(0.0, upper), method="bounded",
                                    options={"xatol": 1e-12})
    tau = float(best.x) if profile(best.x)[1] > profile(0.0)[1] else 0.0
    mu, loglik = profile(tau)
    weights = ses**2 / (ses**2 + tau**2)
    sds = np.sqrt(ses**2 * tau**2 / (ses**2 + tau**2))
    return {"mu": float(mu), "tau": tau, "loglik": float(loglik), "weights": weights,
            "means": weights * mu + (1 - weights) * y, "sds": sds}


table = pd.read_csv("review_table.csv").set_index("manager")
fit = partial_pooling(table["alpha"], table["alpha_se"])
pooled = pd.Series(fit["means"], index=table.index)
sds = pd.Series(fit["sds"], index=table.index)
SW, GS = "Shearwater Global Growth", "Greenshank Equity Income"

FINDINGS = {
    "mu": fit["mu"],
    "tau": fit["tau"],
    "top_by_raw": table["alpha"].idxmax(),
    "top_by_pooled": pooled.idxmax(),
    "shearwater_raw": float(table.loc[SW, "alpha"]),
    "shearwater_pooled": float(pooled[SW]),
    "greenshank_pooled": float(pooled[GS]),
    "shearwater_prob_positive": float(stats.norm.sf(0, pooled[SW], sds[SW])),
    "raw_spread": float(table["alpha"].std(ddof=1)),
    "pooled_spread": float(pooled.std(ddof=1)),
    "explanation": "Pooled towards a population whose spread the twenty records estimate, Shearwater's four noisy years fall "
                   "from 6.9% to about 1.5% while Greenshank's twenty precise years keep most of their 4.0%. The pooled "
                   "figures treat the population's spread as known, which twenty records cannot really establish.",
}
print(pd.DataFrame({"raw": table["alpha"], "se": table["alpha_se"], "weight": fit["weights"], "pooled": pooled}).round(4))
print(FINDINGS)
