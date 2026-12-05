# Part 1 (reference): the record.
import numpy as np
import pandas as pd


def record(returns, benchmark, risk_free):
    """The portfolio's and the benchmark's record, compound and arithmetic, on the dates all three share."""
    data = pd.concat([returns, benchmark, risk_free], axis=1).dropna()
    r, bench, f = (data.iloc[:, k].to_numpy(float) for k in range(3))
    n = len(r)
    total, benchmark_total = np.prod(1 + r) - 1, np.prod(1 + bench) - 1
    excess = r - f
    sharpe = excess.mean() / excess.std(ddof=1) * np.sqrt(252)
    return {
        "total_return": float(total), "benchmark_total_return": float(benchmark_total),
        "annual_geometric": float((1 + total) ** (252 / n) - 1),
        "benchmark_annual_geometric": float((1 + benchmark_total) ** (252 / n) - 1),
        "annual_arithmetic": float(252 * r.mean()), "benchmark_annual_arithmetic": float(252 * bench.mean()),
        "volatility": float(r.std(ddof=1) * np.sqrt(252)), "benchmark_volatility": float(bench.std(ddof=1) * np.sqrt(252)),
        "active_arithmetic": float(252 * (r - bench).mean()),
        "sharpe": float(sharpe), "sharpe_se": float(np.sqrt((252 + sharpe ** 2 / 2) / n)),
    }


def active_interval(returns, benchmark, block, resamples, level, rng):
    """Percentile interval for the annualised mean active return from a circular block bootstrap."""
    data = pd.concat([returns, benchmark], axis=1).dropna()
    active = (data.iloc[:, 0] - data.iloc[:, 1]).to_numpy(float)
    n = len(active)
    blocks = -(-n // block)
    starts = rng.integers(0, n, size=(resamples, blocks))
    positions = ((starts[:, :, None] + np.arange(block)) % n).reshape(resamples, blocks * block)[:, :n]
    means = 252 * active[positions].mean(axis=1)
    low, high = np.quantile(means, [(1 - level) / 2, (1 + level) / 2])
    return float(low), float(high)


# Part 2: the decomposition.

def white_regression(y, X):
    """OLS with an intercept; coefficients, White standard errors and R-squared."""
    design = np.column_stack([np.ones(len(y)), X])
    coef = np.linalg.lstsq(design, y, rcond=None)[0]
    residuals = y - design @ coef
    inv = np.linalg.inv(design.T @ design)
    scores = design * residuals[:, None]
    se = np.sqrt(np.diag(inv @ (scores.T @ scores) @ inv))
    r2 = 1 - residuals @ residuals / ((y - y.mean()) ** 2).sum()
    return coef, se, r2


def market_split(returns, market, risk_free):
    """The CAPM split of a portfolio's outperformance of its market."""
    data = pd.concat([returns, market, risk_free], axis=1).dropna()
    r, m, f = (data.iloc[:, k].to_numpy(float) for k in range(3))
    coef, se, _ = white_regression(r - f, m - f)
    return {"alpha": 252 * coef[0], "alpha_se": 252 * se[0], "beta": coef[1],
            "outperformance": 252 * (r - m).mean(), "market_part": (coef[1] - 1) * 252 * (m - f).mean(),
            "treynor": 252 * (r - f).mean() / coef[1]}


def factor_split(excess_returns, factors):
    """Alpha, loadings and each exposure's contribution to the mean excess return."""
    data = pd.concat([excess_returns.rename("__portfolio__"), factors], axis=1).dropna()
    y = data.pop("__portfolio__").to_numpy(float)
    coef, se, r2 = white_regression(y, data.to_numpy(float))
    means = 252 * data.mean()
    loadings = dict(zip(data.columns, coef[1:]))
    return {"alpha": 252 * coef[0], "alpha_se": 252 * se[0], "loadings": loadings,
            "contributions": {name: loadings[name] * means[name] for name in data.columns}, "r2": r2}


def regime_correlation(a, b, regimes):
    """The correlation of two return series within each regime."""
    data = pd.concat({"a": a, "b": b, "regime": regimes}, axis=1).dropna()
    return pd.Series({label: group["a"].corr(group["b"]) for label, group in data.groupby("regime")})


def effective_bets(weights, cov):
    """1 / sum of squared variance shares across the covariance matrix's principal components."""
    w = weights.reindex(cov.index).to_numpy(float)
    sigma = cov.to_numpy(float)
    values, vectors = np.linalg.eigh(sigma)
    shares = values * (vectors.T @ w) ** 2 / (w @ sigma @ w)
    return float(1 / np.sum(shares ** 2))


models = pd.read_csv("model_portfolios_daily.csv", parse_dates=["date"]).set_index("date")
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna()
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
rf = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"] / 252
assets = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")
regimes = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")

flagship = models["flagship"]
print("market:", {k: round(float(v), 4) for k, v in market_split(flagship, index, rf).items()})
split = factor_split(flagship - assets["RF"], assets[["EQUITY", "BOND", "GOLD"]])
print("asset classes:", round(split["alpha"], 5), {k: round(float(v), 3) for k, v in split["loadings"].items()},
      {k: round(float(v), 4) for k, v in split["contributions"].items()}, round(split["r2"], 4))
print(regime_correlation(assets["EQUITY"], assets["BOND"], regimes).round(3))
weights = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})
cov = nav[list(weights.index)].pct_change().cov() * 252
print(f"effective bets {effective_bets(weights, cov):.2f}, effective holdings {1 / (weights ** 2).sum():.2f}")
