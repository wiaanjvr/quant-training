import numpy as np
import pandas as pd

NU = 5


def scenarios(values, cov, note, horizon, n, rng, dist):
    """Total P&L (shares and note) in each of n scenarios, normal or multivariate t with the same covariance."""
    holding_values = values.reindex(cov.index).to_numpy(dtype=float)
    draws = rng.standard_normal((n, len(holding_values))) @ np.linalg.cholesky(cov.to_numpy(dtype=float)).T
    if dist == "t":
        draws = draws * np.sqrt((NU - 2) / NU) / np.sqrt(rng.chisquare(NU, (n, 1)) / NU)
    elif dist != "normal":
        raise ValueError(f"dist must be 'normal' or 't', not {dist!r}")
    returns = np.sqrt(horizon) * draws
    ratio = note["spot_ratio"] * (1 + returns[:, cov.index.get_loc(note["underlying"])])
    payoff = note["coupon"] + np.where(ratio >= note["barrier"], 1.0, ratio)
    return returns @ holding_values + note["notional"] * (payoff - note["price"])


def mc_var(values, cov, note, horizon, confidence, n, rng, dist="normal"):
    """Simulated VaR of everything, with its standard error from the order statistics either side of the quantile."""
    pnl = scenarios(values, cov, note, horizon, n, rng, dist)
    tail = 1 - confidence
    step = np.sqrt(tail * (1 - tail) / n)
    se = (np.quantile(pnl, tail + step) - np.quantile(pnl, tail - step)) / 2
    return {"var": float(-np.quantile(pnl, tail)), "se": float(se)}


returns = pd.read_csv("kaltenbach_returns.csv", parse_dates=["date"]).set_index("date")
cov = returns.cov()
values = pd.read_csv("kaltenbach_positions.csv").set_index("ticker")["value_eur"].reindex(cov.index).fillna(0.0)
note = {"underlying": "FNM", "notional": 2_000_000.0, "price": 1.035, "spot_ratio": 28.62 / 35.00, "coupon": 0.09,
        "barrier": 0.75}
n = 300_000
normal = mc_var(values, cov, note, 21, 0.99, n, np.random.default_rng(20261223))
fat = mc_var(values, cov, note, 21, 0.99, n, np.random.default_rng(20261224), dist="t")
FINDINGS = {
    "normal_var99": normal["var"], "normal_se99": normal["se"], "t_var99": fat["var"], "t_se99": fat["se"],
    "paths_for_10000": n * (normal["se"] / 10_000) ** 2,
    "dominant": "model choice" if abs(fat["var"] - normal["var"]) > 3 * max(normal["se"], fat["se"]) else "simulation error",
}
report = f"""# Kaltenbach Family Office: simulated VaR

## Method
{n:,} scenarios of 21-day returns for the family's 15 shares and Fenwick Medical, drawn with the Cholesky factor of the
daily sample covariance of three years of euro returns, under a normal model and under a multivariate t with 5 degrees
of freedom and the same covariance. The structured note is valued at maturity in each scenario.

## Results
One-month 99% VaR of everything, in euros: {normal['var']:,.0f} under the normal model (simulation standard error
{normal['se']:,.0f}) and {fat['var']:,.0f} under the t model (standard error {fat['se']:,.0f}). About
{FINDINGS['paths_for_10000']:,.0f} scenarios would bring the normal standard error to 10,000.

## Limitations
The standard error measures simulation noise only. The choice of tail model moves the figure far more, the covariance
is estimated from three years that may not resemble the next month, and the note's issuer credit, its liquidity and
any change to the holdings during the month are outside the model. VaR is not the most the family can lose.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
