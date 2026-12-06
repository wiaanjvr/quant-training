import numpy as np

def audit_stationarity(values, candidate_periods):
    y = np.asarray(values, dtype=float)
    if y.ndim != 1 or len(y) < 6 or not np.isfinite(y).all() or not candidate_periods:
        raise ValueError("need a finite series and candidate periods")
    levels = []
    for period in candidate_periods:
        if not isinstance(period, int) or period < 1 or period >= len(y):
            raise ValueError("period is invalid")
        diff = y[period:] - y[:-period]
        lag = float(np.corrcoef(diff[:-1], diff[1:])[0, 1]) if len(diff) > 2 and np.std(diff) > 0 else 0.0
        levels.append({"period": period, "mean_abs_level": float(np.mean(np.abs(diff))),
                       "absolute_lag_one": abs(lag), "difference": diff.tolist()})
    best = min(levels, key=lambda row: (row["absolute_lag_one"], row["period"]))
    return {"candidates": levels, "selected_period": best["period"],
            "limitations": "A selected differencing order is sample dependent and must be checked on rolling origins; stationarity does not imply forecastability."}
