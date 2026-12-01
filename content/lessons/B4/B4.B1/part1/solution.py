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


def test_coin_flip_power():
    # with 50% power the power quantile is 0, so the years are (1.96 x te / edge)^2
    assert np.isclose(years_needed(0.01, 0.0357, 0.5, 0.05), (stats.norm.ppf(0.975) * 3.57) ** 2)


def test_square_law():
    assert np.isclose(years_needed(0.02, 0.04), years_needed(0.01, 0.04) / 4)


def test_known_value():
    # (1.959964 + 0.841621) x 0.05 / 0.01 = 14.0079, squared
    assert np.isclose(years_needed(0.01, 0.05), 196.22, atol=0.01)


buy = pd.read_csv("buy_list.csv")
fees = pd.read_csv("managers.csv").set_index("manager")["fee"]
halberd = buy[buy["manager"] == "Halberd Active Equity"]
fit = manager_regression(halberd["fund_return"], halberd["benchmark_return"], 3)
print({key: round(float(value), 4) for key, value in fit.items()})
print("90% interval:", alpha_interval(halberd["fund_return"], halberd["benchmark_return"], 6, 5_000, 0.90,
                                      np.random.default_rng(20261201)))
print("years needed:", round(years_needed(fees["Halberd Active Equity"], fit["residual_vol"]), 1))
