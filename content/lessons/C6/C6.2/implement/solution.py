import numpy as np
import pandas as pd

COLUMNS = ["peak", "trough", "recovery", "depth", "decline", "recovery_days", "duration", "ongoing"]


def drawdown_series(values):
    """V_t / running peak - 1 from the first value on; exactly 0.0 on every new or equal peak."""
    clean = values.dropna()
    return clean / clean.cummax() - 1


def max_drawdown(values):
    """The most negative drawdown, or 0.0 if the series never falls below a previous peak."""
    return float(min(drawdown_series(values).min(), 0.0))


def drawdown_episodes(values):
    """One row per run of dates under water, with its peak, trough and recovery dates and durations in rows."""
    dd = drawdown_series(values)
    dates, x = dd.index, dd.to_numpy()
    rows, i, n = [], 0, len(x)
    while i < n:
        if x[i] >= 0:
            i += 1
            continue
        j = i
        while j < n and x[j] < 0:
            j += 1
        peak, trough = i - 1, i + int(np.argmin(x[i:j]))
        recovered = j < n
        rows.append({
            "peak": dates[peak], "trough": dates[trough], "recovery": dates[j] if recovered else pd.NaT,
            "depth": float(x[trough]), "decline": trough - peak,
            "recovery_days": float(j - trough) if recovered else np.nan,
            "duration": (j if recovered else n - 1) - peak, "ongoing": not recovered,
        })
        i = j
    return pd.DataFrame(rows, columns=COLUMNS)


values = pd.read_csv("model_values.csv", parse_dates=["date"]).set_index("date")
for model in values.columns:
    episodes = drawdown_episodes(values[model])
    deepest = episodes.loc[episodes["depth"].idxmin()]
    print(f"{model:9s} max drawdown {max_drawdown(values[model]):.4f}; deepest from {deepest['peak'].date()}, "
          f"{deepest['duration']} days{' (ongoing)' if deepest['ongoing'] else ''}; {len(episodes)} episodes")
