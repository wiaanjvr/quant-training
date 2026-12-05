import numpy as np
import pandas as pd

BATCH = 5_000


def path_statistics(annual_return, volatility, days, n_paths, rng):
    """Maximum drawdown and longest time under water (business days) of each simulated path, in batches."""
    mdd, longest = [], []
    positions = np.arange(days + 1)
    for start in range(0, n_paths, BATCH):
        size = min(BATCH, n_paths - start)
        daily = rng.normal(annual_return / 252, volatility / np.sqrt(252), (size, days))
        value = np.concatenate([np.ones((size, 1)), np.cumprod(1 + daily, axis=1)], axis=1)
        drawdown = value / np.maximum.accumulate(value, axis=1) - 1
        at_peak = drawdown == 0
        last_peak = np.maximum.accumulate(np.where(at_peak, positions, 0), axis=1)
        finished = np.where(at_peak[:, 1:], positions[1:] - last_peak[:, :-1], 0)
        finished = np.where(finished > 1, finished, 0)
        mdd.append(drawdown.min(axis=1))
        longest.append(np.maximum(finished.max(axis=1), days - last_peak[:, -1]))
    return np.concatenate(mdd), np.concatenate(longest)


def summarise(mdd, longest):
    return {"median_drawdown": float(np.median(mdd)), "bad_drawdown": float(np.quantile(mdd, 0.10)),
            "prob_20": float(np.mean(mdd <= -0.20)), "median_longest": float(np.median(longest))}


def drawdown_outlook(annual_return, volatility, days, n_paths, rng):
    """Median and 10th-percentile maximum drawdown, P(MDD <= -20%) and median longest time under water."""
    return summarise(*path_statistics(annual_return, volatility, days, n_paths, rng))


growth = pd.read_csv("model_values.csv", parse_dates=["date"]).set_index("date")["growth"]
returns = growth.pct_change().dropna()
mu, sigma = float(returns.mean() * 252), float(returns.std() * np.sqrt(252))
observed = float((growth / growth.cummax() - 1).min())

rng = np.random.default_rng(20261207)
mdd, longest = path_statistics(mu, sigma, 756, 40_000, rng)
outlook = summarise(mdd, longest)
share = float(np.mean(mdd <= observed))
verdict = "unusually deep" if share < 0.10 else "unusually shallow" if share > 0.90 else "typical"
FINDINGS = {"mu": mu, "sigma": sigma, **outlook, "observed": observed, "observed_share": share, "verdict": verdict}

report = f"""# Growth model: what three years can bring

## Method
Daily simple returns drawn independently from a normal distribution with the Growth model's own annualised mean
({mu:.2%}) and volatility ({sigma:.2%}) over 2023-11 to 2026-10, 40,000 paths of 756 business days each, starting at 1.
For each path, the maximum drawdown from the running peak and the longest time under water in business days.

## Results
The median simulated three-year maximum drawdown is {outlook['median_drawdown']:.1%}; one path in ten falls further
than {outlook['bad_drawdown']:.1%}, and {outlook['prob_20']:.0%} of paths fall 20% or more. The median longest time
under water is {outlook['median_longest']:.0f} business days. Growth's actual maximum drawdown was {observed:.2%}, a fall
that {share:.0%} of simulated paths matched or exceeded: {verdict}.

## Limitations
The outlook rests on a mean return that three years estimate only to about eight points a year either way; a lower
mean means deeper and much longer drawdowns. Independent normal days ignore volatility clustering and fat tails, which
string bad days together in real crises, so deep falls are more likely than shown. The figures describe a model, not a
forecast, and none of them is a worst case.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
