import numpy as np
import pandas as pd
from scipy import stats


def _average_correlation(returns):
    corr = returns.corr().to_numpy()
    n = len(corr)
    return float((corr.sum() - n) / (n * (n - 1)))


def _volatility(returns, weights):
    w = weights.reindex(returns.columns, fill_value=0.0).to_numpy(dtype=float)
    return float(np.sqrt(w @ (returns.cov().to_numpy() * 252) @ w))


def regime_risk(returns, weights, regimes):
    """Days, annualised portfolio volatility and average pairwise correlation, regime by regime and overall."""
    labels = regimes.reindex(returns.index)
    rows = {}
    for label in sorted(labels.dropna().unique()):
        part = returns[labels == label]
        rows[label] = {"days": len(part), "volatility": _volatility(part, weights),
                       "average_correlation": _average_correlation(part)}
    rows["all"] = {"days": len(returns), "volatility": _volatility(returns, weights),
                   "average_correlation": _average_correlation(returns)}
    return pd.DataFrame.from_dict(rows, orient="index")


weights = pd.read_csv("okafor_weights.csv").set_index("ticker")["weight"]
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
currency = pd.read_csv("securities.csv").set_index("ticker")["currency"]
regimes = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
returns = pd.DataFrame({t: prices[t] * fx[currency[t]] for t in weights.index}).pct_change().iloc[1:]

table = regime_risk(returns, weights, regimes)
paired = regime_risk(returns, weights, regimes.replace({"bear": "stress", "high_volatility": "stress"}))
print(table.round(4))

labels = regimes.reindex(returns.index)
calm = returns[labels == "calm"]
stress = returns[labels.isin(["bear", "high_volatility"])]
fisher = [np.arctanh(part["ELB"].corr(part["FEL"])) for part in (calm, stress)]
z_diff = (fisher[1] - fisher[0]) / np.sqrt(1 / (len(calm) - 3) + 1 / (len(stress) - 3))
p_pair = float(2 * stats.norm.sf(abs(z_diff)))

FINDINGS = {
    "volatility": float(table.loc["all", "volatility"]),
    "calm": float(table.loc["calm", "volatility"]),
    "stress": float(paired.loc["stress", "volatility"]),
    "calm_correlation": float(table.loc["calm", "average_correlation"]),
    "stress_correlation": float(paired.loc["stress", "average_correlation"]),
    "pair_p_value": p_pair,
    "pair_significant": bool(p_pair < 0.05),
    "report": "three-year volatility with its calm-to-stress range",
}
print({k: round(v, 4) if isinstance(v, float) else v for k, v in FINDINGS.items()})

report = f"""# Okafor Family Trust: risk in calm and stressed markets

## Method
Daily returns in dollars of the trust's 25 holdings from 2 November 2023 to 30 October 2026, with today's weights held
constant. Volatility is the annualised sample covariance (x 252) applied to the weights; the market's regimes come from
the firm's regime calendar, and stress means the bear and high-volatility days together.

## Results
Over all {int(table.loc["all", "days"])} days the portfolio's volatility was {FINDINGS["volatility"]:.1%}. On calm days it
was {FINDINGS["calm"]:.1%}; on stress days {FINDINGS["stress"]:.1%}. The average correlation between holdings rose from
{FINDINGS["calm_correlation"]:.2f} on calm days to {FINDINGS["stress_correlation"]:.2f} under stress, so diversification
helped least when it was needed most.

## Limitations
These figures describe three particular years with two bear spells and two volatile ones. The next crisis can
be more violent than the worst regime here and correlations can rise further. Historical volatility is not a limit on
losses, and the regime figures rest on few days (57 high-volatility days), so they are themselves uncertain.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
