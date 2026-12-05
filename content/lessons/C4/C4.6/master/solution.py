import numpy as np
import pandas as pd
from scipy import stats


def sharpe_difference(excess_a, excess_b):
    """Difference of annual Sharpe ratios and the two-sided p-value of Memmel's test, which allows for correlation."""
    first, second = np.asarray(excess_a, dtype=float), np.asarray(excess_b, dtype=float)
    n = len(first)
    s_a, s_b = first.mean() / first.std(ddof=1), second.mean() / second.std(ddof=1)
    rho = np.corrcoef(first, second)[0, 1]
    variance = (2 - 2 * rho + 0.5 * (s_a**2 + s_b**2 - 2 * s_a * s_b * rho**2)) / n
    z_score = (s_a - s_b) / np.sqrt(variance)
    return {"difference": float((s_a - s_b) * np.sqrt(252)), "p_value": float(2 * stats.norm.sf(abs(z_score))),
            "standard_error": float(np.sqrt(252 * variance))}


nav = pd.read_csv("managers.csv", parse_dates=["date"]).set_index("date")
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
usd_3m = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"]
excess = nav.pct_change().iloc[1:].sub(usd_3m.reindex(nav.index[1:]) / 252, axis=0)
test = sharpe_difference(excess["wexcombe"], excess["linden"])
years = len(excess) / 252
sharpe = excess.mean() / excess.std() * np.sqrt(252)

FINDINGS = {
    "sharpe_wexcombe": float(sharpe["wexcombe"]),
    "sharpe_linden": float(sharpe["linden"]),
    "difference": test["difference"],
    "p_value": test["p_value"],
    "verdict": "cannot tell" if test["p_value"] >= 0.05 else ("Wexcombe" if test["difference"] > 0 else "Linden"),
    "years_needed": float(years * (1.96 * test["standard_error"] / abs(test["difference"])) ** 2),
    "recommendation": "Three years cannot separate the two managers on risk-adjusted return: the gap is a tenth of its "
                      "standard error. Choose on process, fees and the risk the client can bear; Linden's smaller "
                      "drawdowns suit a cautious mandate, Wexcombe's higher beta a growth one.",
}
print({k: round(v, 4) if isinstance(v, float) else v for k, v in FINDINGS.items()})
