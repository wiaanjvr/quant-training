# Part 1 (reference): three markets.
import math

import numpy as np
import pandas as pd
from scipy import stats


def family_returns(positions, prices, nav, bond_returns, fx_rates, base):
    """Each holding's daily return in the base currency on every date, and its value there today."""
    closes = prices.pivot(index="date", columns="ticker", values="close")
    navs = nav.pivot(index="date", columns="fund_id", values="nav")
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    in_base = usd.div(usd[base], axis=0)
    returns, values = {}, {}
    for p in positions.itertuples():
        if p.kind == "bond":
            move = in_base[p.currency].pct_change().reindex(bond_returns.index)
            returns[p.holding] = (1 + bond_returns[p.holding]) * (1 + move) - 1
            values[p.holding] = p.custodian_value
        else:
            level = (closes[p.holding] if p.kind == "share" else navs[p.holding]) * in_base[p.currency]
            returns[p.holding] = level.pct_change()
            values[p.holding] = p.quantity * level.iloc[-1]
    return pd.DataFrame(returns).dropna(), pd.Series(values)


def condition_figures(returns, weights, confidence=0.99):
    """One condition's 1-day figures from its days' returns: today's weights held constant."""
    w = weights.reindex(returns.columns)
    r = returns @ w
    q = np.quantile(r, 1 - confidence)
    cov = returns.cov()
    corr = returns.corr().to_numpy()
    return {"volatility": float(r.std() * np.sqrt(252)), "var_hist": float(-q), "es_hist": float(-r[r <= q].mean()),
            "var_param": float(stats.norm.ppf(confidence) * r.std()),
            "avg_correlation": float(corr[~np.eye(len(corr), dtype=bool)].mean()),
            "top_marginal": (cov @ w).idxmax()}


def crisis_covariance(stressed_returns):
    """The stressed days' volatilities with their correlations moved halfway to one (daily)."""
    sd = stressed_returns.std()
    corr = 0.5 * stressed_returns.corr() + 0.5
    return corr * np.outer(sd, sd)


def mc_var(weights, cov, confidence, n, rng, dist="t", nu=5):
    """1-day VaR and ES of a linear portfolio by simulation: normal, or multivariate t with one chi-square per scenario."""
    w = weights.reindex(cov.index).to_numpy(dtype=float)
    draws = rng.standard_normal((n, len(w))) @ np.linalg.cholesky(cov.to_numpy(dtype=float)).T
    if dist == "t":
        draws = draws * math.sqrt((nu - 2) / nu) / np.sqrt(rng.chisquare(nu, size=(n, 1)) / nu)
    pnl = draws @ w
    q = np.quantile(pnl, 1 - confidence)
    return {"var": float(-q), "es": float(-pnl[pnl <= q].mean())}


# Part 2: the record.
from numpy.lib.stride_tricks import sliding_window_view


def _term(count, probability):
    return count * np.log(probability) if count > 0 else 0.0


def var_backtest(returns, confidence=0.99, window=250):
    """Historical VaR from the `window` returns before each day; exceedances, the two tests, the depth of the failures."""
    x = returns.to_numpy(dtype=float)
    forecasts = -np.quantile(sliding_window_view(x[:-1], window), 1 - confidence, axis=1)
    outcome = x[window:]
    flags = outcome < -forecasts
    n, k, p = len(flags), int(flags.sum()), 1 - confidence
    pof = -2 * ((_term(n - k, 1 - p) + _term(k, p)) - (_term(n - k, 1 - k / n) + _term(k, k / n)))
    a, b = flags[:-1], flags[1:]
    n00, n01, n10, n11 = int((~a & ~b).sum()), int((~a & b).sum()), int((a & ~b).sum()), int((a & b).sum())
    pi = (n01 + n11) / (n - 1)
    pi01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    pi11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    ind = -2 * ((_term(n00 + n10, 1 - pi) + _term(n01 + n11, pi))
                - (_term(n00, 1 - pi01) + _term(n01, pi01) + _term(n10, 1 - pi11) + _term(n11, pi11)))
    return {"forecasts": pd.Series(forecasts, index=returns.index[window:]), "exceedances": k,
            "kupiec_p": float(stats.chi2.sf(pof, 1)), "independence_p": float(stats.chi2.sf(ind, 1)),
            "mean_exceedance_loss": float(-outcome[flags].mean()) if k else 0.0}


def clustering(returns, lag=1):
    """Autocorrelation of squared returns at a lag: volatility clustering (C6 sheet, section 5)."""
    return float((returns ** 2).autocorr(lag))


def drawdown_probability(returns, threshold, days, block, n, rng):
    """Share of circular block-bootstrap paths of `days` returns whose maximum drawdown is `threshold` or worse."""
    x = np.asarray(returns, dtype=float)
    k = math.ceil(days / block)
    starts = rng.integers(0, len(x), size=(n, k))
    index = ((starts[:, :, None] + np.arange(block)).reshape(n, -1)[:, :days]) % len(x)
    growth = np.cumprod(np.c_[np.ones(n), 1 + x[index]], axis=1)
    worst = (growth / np.maximum.accumulate(growth, axis=1) - 1).min(axis=1)
    return float((worst <= threshold).mean())


positions = pd.read_csv("bekker_positions.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"])
bond_returns = pd.read_csv("bond_returns.csv", parse_dates=["date"]).set_index("date")
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
returns, values = family_returns(positions, prices, nav, bond_returns, fx_rates, "ZAR")
trust = returns @ (values / values.sum()).reindex(returns.columns)
record = var_backtest(trust)
growth = np.cumprod(np.r_[1.0, 1 + trust.to_numpy()])

FINDINGS = {
    "exceedances": record["exceedances"],
    "kupiec_p": record["kupiec_p"],
    "independence_p": record["independence_p"],
    "mean_exceedance_loss": record["mean_exceedance_loss"],
    "clustering": clustering(trust),
    "month_var_scaled": float(-np.quantile(trust, 0.05) * np.sqrt(21)),
    "month_var_direct": float(-np.quantile(growth[21:] / growth[:-21] - 1, 0.05)),
    "drawdown_probability": drawdown_probability(trust, -0.10, 252, 21, 5_000, np.random.default_rng(20261201)),
}
for key, value in FINDINGS.items():
    print(f"{key:22s} {value:,.5f}")
