import numpy as np
import pandas as pd
from scipy import stats


def term(count, probability):
    return count * np.log(probability) if count > 0 else 0.0


def kupiec_lr(n, x, p):
    phat = x / n
    return -2 * ((term(n - x, 1 - p) + term(x, p)) - (term(n - x, 1 - phat) + term(x, phat)))


def independence_lr(flags):
    before, after = flags[:-1], flags[1:]
    n00, n01 = int((~before & ~after).sum()), int((~before & after).sum())
    n10, n11 = int((before & ~after).sum()), int((before & after).sum())
    pi = (n01 + n11) / (len(flags) - 1)
    pi01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    pi11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    restricted = term(n00 + n10, 1 - pi) + term(n01 + n11, pi)
    free = term(n00, 1 - pi01) + term(n01, pi01) + term(n10, 1 - pi11) + term(n11, pi11)
    return -2 * (restricted - free)


def backtest_var(returns, model, confidence, window=250):
    """VaR forecasts from returns before each day, exceedances, Kupiec, Christoffersen and conditional coverage."""
    x = returns.to_numpy(dtype=float)
    if model == "historical":
        var = np.array([-np.quantile(x[t - window:t], 1 - confidence) for t in range(window, len(x))])
    elif model == "ewma":
        sigma = np.sqrt(returns.pow(2).ewm(alpha=0.06, adjust=False).mean().to_numpy())
        var = stats.norm.ppf(confidence) * sigma[window - 1:-1]
    else:
        raise ValueError(f"model must be 'historical' or 'ewma', not {model!r}")
    outcome = x[window:]
    flags = outcome < -var
    n, k = len(flags), int(flags.sum())
    pof, ind = kupiec_lr(n, k, 1 - confidence), independence_lr(flags)
    return {
        "forecasts": pd.Series(var, index=returns.index[window:]),
        "days": n,
        "exceedances": k,
        "kupiec_p": float(stats.chi2.sf(pof, 1)),
        "independence_p": float(stats.chi2.sf(ind, 1)),
        "coverage_p": float(stats.chi2.sf(pof + ind, 2)),
        "mean_exceedance_loss": float(-outcome[flags].mean()) if k else 0.0,
    }


levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = levels.pct_change().iloc[1:]
historical = backtest_var(returns, "historical", 0.95)
ewma = backtest_var(returns, "ewma", 0.95)


def passes(result):
    return result["kupiec_p"] >= 0.05 and result["independence_p"] >= 0.05


FINDINGS = {
    "historical_exceedances": historical["exceedances"], "historical_kupiec_p": historical["kupiec_p"],
    "historical_independence_p": historical["independence_p"], "ewma_exceedances": ewma["exceedances"],
    "ewma_kupiec_p": ewma["kupiec_p"], "ewma_independence_p": ewma["independence_p"],
    "preferred": "ewma" if passes(ewma) and not passes(historical) else
                 "historical" if passes(historical) and not passes(ewma) else "neither",
}
first, last = historical["forecasts"].index[0].date(), historical["forecasts"].index[-1].date()
report = f"""# VaR model review: universe index, 1-day 95%

## Method
Two models forecast each day's 95% VaR from the returns before it, from {first} to {last} ({historical['days']} days):
historical simulation on the previous 250 returns, and a normal VaR from the firm's EWMA volatility (lambda 0.94).
Exceedances are tested with Kupiec's proportion-of-failures test and Christoffersen's independence test at 5%.

## Results
Historical: {historical['exceedances']} exceedances, Kupiec p = {historical['kupiec_p']:.3f}, independence
p = {historical['independence_p']:.4f}; losses on exceedance days averaged {historical['mean_exceedance_loss']:.2%}.
EWMA: {ewma['exceedances']} exceedances, Kupiec p = {ewma['kupiec_p']:.3f}, independence p = {ewma['independence_p']:.4f};
losses on exceedance days averaged {ewma['mean_exceedance_loss']:.2%}. Preferred: {FINDINGS['preferred']}.

## Limitations
A passed backtest says only that the failures over about two years were not detectably wrong; the tests have little
power over a sample this short, the history contains few crises, and a model that passes at 95% can fail at 99% or in
a liquidity crisis. Exceedance counts ignore how deep the failures go, which Expected Shortfall measures.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
