import numpy as np

RELATIVES = [1.80, 0.95, 0.40]   # approved, delayed, rejected
PROBS = [0.30, 0.45, 0.25]


def scenario_profile(values, probs):
    """Mean, standard deviation, skewness and excess kurtosis of a discrete random variable."""
    values, probs = np.asarray(values, dtype=float), np.asarray(probs, dtype=float)
    mu = (values * probs).sum()
    var, m3, m4 = (((values - mu) ** k * probs).sum() for k in (2, 3, 4))
    return {"mean": float(mu), "sd": float(np.sqrt(var)), "skewness": float(m3 / var**1.5),
            "excess_kurtosis": float(m4 / var**2 - 3)}


def position_sd(amount, values, probs):
    """Standard deviation, in money, of a position worth amount before the announcement: sd(aX) = a sd(X)."""
    return amount * scenario_profile(values, probs)["sd"]


profile = scenario_profile(RELATIVES, PROBS)
print({k: round(v, 4) for k, v in profile.items()})
print(f"GBP 2,000,000 position: standard deviation GBP {position_sd(2_000_000, RELATIVES, PROBS):,.0f}")
