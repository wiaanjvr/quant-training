# Explore: a model portfolio's worst fall, and the falls a portfolio like it should expect. Nothing here is graded.
import numpy as np
import pandas as pd

model = "growth"        # cautious, income, balanced, growth or flagship
mu = None               # annual mean return for the simulation; None uses the model's own
years = 3
paths = 2000

values = pd.read_csv("model_values.csv", parse_dates=["date"]).set_index("date")[model].dropna()
drawdown = values / values.cummax() - 1
trough = drawdown.idxmin()
peak = values[:trough].idxmax()
after = values[trough:]
back = after.index[after >= values[peak]]
recovery = back[0] if len(back) else None
days = (values.index.get_loc(recovery) if recovery is not None else len(values) - 1) - values.index.get_loc(peak)
print(f"{model}: deepest fall {drawdown.min():.2%}, peak {peak.date()}, trough {trough.date()}, "
      f"recovered {recovery.date() if recovery is not None else 'not yet'}, {days} business days under water")

returns = values.pct_change().dropna()
m = returns.mean() * 252 if mu is None else mu
s = returns.std() * np.sqrt(252)
rng = np.random.default_rng(20261205)
sim = rng.normal(m / 252, s / np.sqrt(252), (paths, 252 * years))
path = np.concatenate([np.ones((paths, 1)), np.cumprod(1 + sim, axis=1)], axis=1)
mdd = (path / np.maximum.accumulate(path, axis=1) - 1).min(axis=1)
print(f"simulated with mu {m:.2%}, sigma {s:.2%}, {years} years, {paths} paths:")
print(f"  median maximum drawdown {np.median(mdd):.1%}, one in ten worse than {np.quantile(mdd, 0.10):.1%}, "
      f"share at least 20% {np.mean(mdd <= -0.20):.0%}")
