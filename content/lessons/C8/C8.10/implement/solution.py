import numpy as np
import pandas as pd

STRESS = ("bear", "high_volatility")


def regime_indicators(levels, vol_window=21, trend_window=63, vol_limit=0.20):
    """Trailing volatility, trend and the firm's stress flag at each close, from levels up to that close."""
    returns = levels.pct_change()
    out = pd.DataFrame({
        "vol": returns.rolling(vol_window).std() * np.sqrt(252),
        "trend": levels / levels.rolling(trend_window).mean() - 1,
    }).dropna()
    out["stress"] = ((out["vol"] > vol_limit) | (out["trend"] < 0)).astype(int)
    return out


def conditional_rates(flags, labels):
    """How the flag and the hindsight labels agree, on the dates both have."""
    both = pd.concat([flags.rename("flag"), labels.rename("label")], axis=1, join="inner").dropna()
    flag = both["flag"] == 1
    stress = both["label"].isin(STRESS)
    return {"flag_share": flag.mean(), "precision": stress[flag].mean(), "recall": flag[stress].mean(),
            "agreement": (flag == stress).mean()}


levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
labels = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
indicators = regime_indicators(levels)
rates = conditional_rates(indicators["stress"], labels)
print(f"From {indicators.index[0].date()}: flagged on {rates['flag_share']:.3f} of days; P(stress label | flag) "
      f"{rates['precision']:.3f}; P(flag | stress label) {rates['recall']:.3f}; agreement {rates['agreement']:.3f}")
