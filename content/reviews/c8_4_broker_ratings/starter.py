import numpy as np
import pandas as pd

rng = np.random.default_rng(20261219)
months = pd.date_range("2025-10-31", periods=12, freq="ME")
table = pd.DataFrame({"month": np.repeat(months, 40), "rating": rng.integers(1, 6, 480)})
table["next_return"] = 0.002 * table["rating"] + rng.normal(0.005, 0.06, 480)

# rating_ic(table)
