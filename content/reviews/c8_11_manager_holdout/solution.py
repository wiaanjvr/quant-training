import math

import numpy as np
import pandas as pd


def locked_manager_holdout(table, development_rows=12):
    """Choose a manager-reporting rule before opening its untouched holdout."""
    if development_rows < 2 or len(table) - development_rows < 2:
        raise ValueError("Development and holdout each need at least two rows.")
    ordered = table.sort_index()
    development = ordered.iloc[:development_rows]
    holdout = ordered.iloc[development_rows:]
    scores = development.mean() / development.std(ddof=1)
    sd = development.std(ddof=1)
    eligible = np.flatnonzero(np.isfinite(scores.to_numpy()) & (sd.to_numpy() > 1e-14))
    if not len(eligible):
        raise ValueError("No rule has a finite development Sharpe ratio.")
    position = int(eligible[np.argmax(scores.iloc[eligible].to_numpy())])
    tail = holdout.iloc[:, position]
    return {
        "choice": str(ordered.columns[position]),
        "holdout_sharpe": float(tail.mean() / tail.std(ddof=1) * math.sqrt(12)),
    }
