import numpy as np
import pandas as pd

rng = np.random.default_rng(20261219)
months = pd.date_range("2025-10-31", periods=12, freq="ME")
table = pd.DataFrame({"month": np.repeat(months, 40), "rating": rng.integers(1, 6, 480)})
table["next_return"] = 0.002 * table["rating"] + rng.normal(0.005, 0.06, 480)


def rating_ic(table):
    """Mean monthly Spearman IC between rating and next return, and its classical t-statistic."""
    ics = table.groupby("month").apply(lambda g: g["rating"].corr(g["next_return"], method="spearman"), include_groups=False)
    return float(ics.mean()), float(ics.mean() / (ics.std(ddof=1) / np.sqrt(len(ics))))


print(rating_ic(table))
