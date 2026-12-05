import numpy as np
import pandas as pd
from scipy import stats


def copula_rho(x, y):
    """Copula correlation from Kendall's tau: sin(pi tau / 2)."""
    return float(np.sin(np.pi * stats.kendalltau(x, y)[0] / 2))


def t_tail_dependence(rho, nu):
    """Tail dependence of a t copula with correlation rho and nu degrees of freedom."""
    if rho <= -1:
        return 0.0
    if rho >= 1:
        return 1.0
    return float(2 * stats.t.cdf(-np.sqrt((nu + 1) * (1 - rho) / (1 + rho)), nu + 1))


fx = pd.read_csv("fx_rates.csv", parse_dates=["date"])
moves = fx.pivot(index="date", columns="currency", values="usd_per_unit").pct_change().dropna()
rho = copula_rho(moves["GBP"], moves["EUR"])
print(f"copula correlation {rho:.3f}, tail dependence at nu = 5: {t_tail_dependence(rho, 5):.3f}")
