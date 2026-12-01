import numpy as np
import pandas as pd
from scipy import stats


def manager_regression(fund, benchmark, lags):
    """Regression alpha against the benchmark, with a Newey-West standard error (Bartlett, no small-sample factor)."""
    y = np.asarray(fund, dtype=float)
    x = np.asarray(benchmark, dtype=float)
    n = len(y)
    X = np.column_stack([np.ones(n), x])
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    resid = y - X @ coef
    Xe = X * resid[:, None]
    S = Xe.T @ Xe
    for lag in range(1, lags + 1):
        G = Xe[lag:].T @ Xe[:-lag]
        S += (1 - lag / (lags + 1)) * (G + G.T)
    bread = np.linalg.inv(X.T @ X)
    se = float(np.sqrt((bread @ S @ bread)[0, 0]))
    t = coef[0] / se
    return {"alpha": 12 * coef[0], "alpha_se": 12 * se, "t": t, "p": 2 * stats.t.sf(abs(t), n - 2),
            "beta": coef[1], "residual_vol": float(np.sqrt(resid @ resid / (n - 2)) * np.sqrt(12)), "months": n}


def alpha_interval(fund, benchmark, block, n_boot, level, rng):
    """Percentile interval for annual alpha from a circular block bootstrap of paired months."""
    y = np.asarray(fund, dtype=float)
    x = np.asarray(benchmark, dtype=float)
    n = len(y)
    k = -(-n // block)
    starts = rng.integers(0, n, size=(n_boot, k))
    positions = ((starts[:, :, None] + np.arange(block)) % n).reshape(n_boot, k * block)[:, :n]
    F, B = y[positions], x[positions]
    dB = B - B.mean(axis=1, keepdims=True)
    slope = (dB * (F - F.mean(axis=1, keepdims=True))).sum(axis=1) / (dB**2).sum(axis=1)
    alpha = 12 * (F.mean(axis=1) - slope * B.mean(axis=1))
    low, high = np.quantile(alpha, [(1 - level) / 2, (1 + level) / 2])
    return float(low), float(high)


def years_needed(edge, tracking_error, power=0.8, level=0.05):
    """Years of data for the given power to detect an annual alpha of `edge`, two-sided, normal approximation."""
    multiplier = stats.norm.ppf(1 - level / 2) + stats.norm.ppf(power)
    return float((multiplier * tracking_error / edge) ** 2)


def holm(p_values, alpha=0.05):
    """Holm's step-down procedure: which hypotheses are rejected, in the order given."""
    p = np.asarray(p_values, dtype=float)
    reject = np.zeros(len(p), dtype=bool)
    for k, i in enumerate(np.argsort(p)):
        if p[i] > alpha / (len(p) - k):
            break
        reject[i] = True
    return reject


PRIOR_SD = 0.02
N_PERM = 10_000


def review(buy_list, managers, rng):
    """The briefing's evidence for every manager, alphabetically, with the verdict."""
    fees = managers.set_index("manager")["fee"]
    rows = {}
    for name in sorted(buy_list["manager"].unique()):
        record = buy_list[buy_list["manager"] == name]
        fund, bench = record["fund_return"].to_numpy(float), record["benchmark_return"].to_numpy(float)
        fit = manager_regression(fund, bench, 3)
        active = fund - bench
        flips = (rng.choice([-1.0, 1.0], size=(N_PERM, len(active))) * active).mean(axis=1)
        weight = PRIOR_SD**2 / (PRIOR_SD**2 + fit["alpha_se"] ** 2)
        mean, sd = weight * fit["alpha"], np.sqrt((1 - weight) * PRIOR_SD**2)
        rows[name] = {"months": fit["months"], "alpha": fit["alpha"], "t": fit["t"], "p": fit["p"],
                      "sign_flip_p": (1 + np.sum(np.abs(flips) >= abs(active.mean()) - 1e-12)) / (N_PERM + 1),
                      "posterior_prob": float(stats.norm.sf(0.0, mean, sd)),  # NAV returns are already net of the fee
                      "years_needed": years_needed(fees[name], fit["residual_vol"])}
    table = pd.DataFrame.from_dict(rows, orient="index")
    table.insert(4, "holm", holm(table["p"]))
    positive = table["alpha"] > 0
    table["verdict"] = np.where(positive & table["holm"], "skill",
                                np.where(positive & (table["p"] < 0.05), "luck", "cannot tell"))
    return table



buy = pd.read_csv("buy_list.csv")
managers = pd.read_csv("managers.csv")
table = review(buy, managers, np.random.default_rng(20261201))
halberd = buy[buy["manager"] == "Halberd Active Equity"]
low, high = alpha_interval(halberd["fund_return"], halberd["benchmark_return"], 6, 5_000, 0.90, np.random.default_rng(20261201))
star = table["alpha"].idxmax()

FINDINGS = {
    "halberd_alpha": float(table.loc["Halberd Active Equity", "alpha"]),
    "halberd_interval_low": low,
    "halberd_interval_high": high,
    "halberd_years_needed": float(table.loc["Halberd Active Equity", "years_needed"]),
    "halberd_verdict": table.loc["Halberd Active Equity", "verdict"],
    "skill_count": int((table["verdict"] == "skill").sum()),
    "luck_count": int((table["verdict"] == "luck").sum()),
    "star_manager": star,
    "star_verdict": table.loc[star, "verdict"],
    "star_probability": float(table.loc[star, "posterior_prob"]),
    "limitations": "These are past records of managers chosen because their records looked good; a method fixed in "
                   "advance can say which records are unusual, not which managers will outperform, and most records "
                   "are far too short to tell skill from luck at all.",
}
print(FINDINGS)
