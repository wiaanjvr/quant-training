# Parts 1 and 2 (reference): the record and the decomposition.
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

history = record(flagship, index, rf)
low, high = active_interval(flagship, index, 21, 5000, 0.90, np.random.default_rng(20261201))
market = market_split(flagship, index, rf)
split = factor_split(flagship - assets["RF"], assets[["EQUITY", "BOND", "GOLD"]])
hedge = regime_correlation(assets["EQUITY"], assets["BOND"], regimes)
weights = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})
bets = effective_bets(weights, nav[list(weights.index)].pct_change().cov() * 252)
drag_gap = ((history["benchmark_annual_arithmetic"] - history["benchmark_annual_geometric"])
            - (history["annual_arithmetic"] - history["annual_geometric"]))
skill = bool(abs(split["alpha"] / split["alpha_se"]) > 2 or abs(market["alpha"] / market["alpha_se"]) > 2)

FINDINGS = {
    "compound_lead": history["total_return"] - history["benchmark_total_return"],
    "active_arithmetic": history["active_arithmetic"],
    "active_low": low,
    "active_high": high,
    "volatility_drag_gap": drag_gap,
    "capm_beta": market["beta"],
    "capm_alpha": market["alpha"],
    "capm_alpha_se": market["alpha_se"],
    "market_part": market["market_part"],
    "factor_alpha": split["alpha"],
    "factor_alpha_se": split["alpha_se"],
    "factor_r2": split["r2"],
    "effective_bets": bets,
    "skill_evidence": skill,
    "explained_by_exposures": bool(split["r2"] > 0.95 and not skill),
    "lead_source": "lower volatility",
    "limitations": "Three years of one market, with two bear markets in it, against a benchmark of shares alone. The "
                   "hedge between shares and bonds held here and failed in the firm's rate-shock stress history, and "
                   "none of these figures is a forecast of the next three years.",
}

loadings = split["loadings"]
report = f"""# The flagship balanced portfolio: why it beat its benchmark

## Summary

Since launch the flagship returned {history['total_return']:.4f} compounded against the index's
{history['benchmark_total_return']:.4f}: a lead of {FINDINGS['compound_lead']:.4f}. That lead is real, and it is not skill. The
flagship holds about half the index's market exposure (beta {market['beta']:.3f}), and in three years when shares beat
cash by little and fell hard in between, lower volatility compounded better. Against what it actually holds, its alpha is
{split['alpha']:.4f} a year with a standard error of {split['alpha_se']:.4f}.

## The record

On an arithmetic basis the flagship trailed: {history['annual_arithmetic']:.4f} a year against
{history['benchmark_annual_arithmetic']:.4f}, an active return of {history['active_arithmetic']:.4f} with a 90% block-bootstrap
interval of {low:.3f} to {high:.3f}. Its volatility was {history['volatility']:.3f} against {history['benchmark_volatility']:.3f},
so it lost {drag_gap:.4f} a year less to volatility drag, which is what turned an arithmetic deficit into a compound lead.
Its Sharpe ratio was {history['sharpe']:.2f} with a standard error of {history['sharpe_se']:.2f}.

## The decomposition

Against the index, beta is {market['beta']:.3f} and alpha {market['alpha']:.4f} (standard error {market['alpha_se']:.4f}); the
market part of the active return is {market['market_part']:.4f}. Against the asset classes, the loadings are
{loadings['EQUITY']:.3f} on equities, {loadings['BOND']:.3f} on bonds and {loadings['GOLD']:.3f} on gold, with an R-squared of
{split['r2']:.4f}. Shares and bonds were negatively correlated in every regime, from {hedge.min():.2f} to {hedge.max():.2f}.
The portfolio's risk is about {bets:.2f} effective bets: almost all of it is the equity market.

## The verdict

The flagship beat the index because it held less of it, in a period that rewarded holding less. There is no evidence of
skill: neither alpha is close to two standard errors from zero, and the asset classes explain {100 * split['r2']:.1f}% of
its daily variation. The fact sheet should compare it with a balanced benchmark, against which it would show its asset
mix and its funds' charges, and little else.

## Limitations

{FINDINGS['limitations']} An alpha that is not significant is not proof that there is none; on three years of data its
interval is wide, and the record says nothing about how the flagship will compare with the index next year.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
