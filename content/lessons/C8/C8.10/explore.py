import numpy as np
import pandas as pd

levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
labels = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]   # hindsight labels
returns = levels.pct_change()

vol = returns.rolling(21).std() * np.sqrt(252)            # trailing: each value uses closes up to its date
trend = levels / levels.rolling(63).mean() - 1
indicators = pd.DataFrame({"vol": vol, "trend": trend}).dropna()
flag = (indicators["vol"] > 0.20) | (indicators["trend"] < 0)
stress = labels.reindex(indicators.index).isin(["bear", "high_volatility"])


def precision_recall(flag, stress):
    """P(stress label | flag) and P(flag | stress label)."""
    return stress[flag].mean(), flag[stress].mean()


p, r = precision_recall(flag, stress)
print(f"Flagged on {flag.mean():.3f} of days; precision {p:.3f}, recall {r:.3f}")
