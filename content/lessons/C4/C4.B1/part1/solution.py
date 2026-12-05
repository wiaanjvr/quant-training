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


def test_up_and_down_is_flat_on_average_and_a_loss_compounded():
    days = pd.bdate_range("2025-01-06", periods=2)
    result = record(pd.Series([0.10, -0.10], index=days), pd.Series([0.0, 0.0], index=days), pd.Series([0.0, 0.0], index=days))
    assert abs(result["active_arithmetic"]) < 1e-12
    assert abs(result["total_return"] - (-0.01)) < 1e-12


def test_geometric_annualises_the_compound_return():
    days = pd.bdate_range("2025-01-06", periods=4)
    r = pd.Series([0.01, -0.02, 0.03, 0.005], index=days)
    result = record(r, r * 0, r * 0)
    assert abs(result["annual_geometric"] - ((1 + result["total_return"]) ** (252 / 4) - 1)) < 1e-12


models = pd.read_csv("model_portfolios_daily.csv", parse_dates=["date"]).set_index("date")
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna()
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
rf = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"] / 252

flagship = record(models["flagship"], index, rf)
for key, value in flagship.items():
    print(f"{key}: {value:.4f}")
low, high = active_interval(models["flagship"], index, 21, 5000, 0.90, np.random.default_rng(20261201))
print(f"active return {flagship['active_arithmetic']:+.4f} a year, 90% interval {low:+.4f} to {high:+.4f}")
