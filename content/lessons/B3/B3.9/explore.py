# Explore: Oriel's 36 months. Nothing here is graded.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

record = pd.read_csv("oriel_record.csv")
excess = record["fund_return"] - record["benchmark_return"]
n = len(excess)
sd = excess.std()                                     # ddof=1, pandas' default
se = sd / np.sqrt(n)
print(f"{n} months: mean excess {excess.mean():.4f} a month, standard error {se:.4f}, ratio {excess.mean() / se:.2f}")

rng = np.random.default_rng(20261201)
means = rng.normal(0.0, sd, size=(10_000, n)).mean(axis=1)   # 10,000 managers with no skill
print(f"No-skill managers with an average at least as high: {(means >= excess.mean()).mean():.3f}")
