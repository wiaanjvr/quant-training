import numpy as np
import pandas as pd


def episodes(column):
    """(peak, trough, recovery or None, depth, duration) for each run of dates under water, by position."""
    clean = column.dropna()
    dd = (clean / clean.cummax() - 1).to_numpy()
    out, i, n = [], 0, len(dd)
    while i < n:
        if dd[i] >= 0:
            i += 1
            continue
        j = i
        while j < n and dd[j] < 0:
            j += 1
        trough = i + int(np.argmin(dd[i:j]))
        out.append((i - 1, trough, j if j < n else None, float(dd[trough]), (j if j < n else n - 1) - (i - 1)))
        i = j
    return clean.index, dd, out


def drawdown_report(values):
    """Deepest drawdown with its dates and time under water, longest time under water, and today's drawdown."""
    rows = []
    for name in values.columns:
        dates, dd, found = episodes(values[name])
        row = {"max_drawdown": 0.0, "peak": pd.NaT, "trough": pd.NaT, "recovery": pd.NaT, "days_under_water": 0,
               "longest_days": 0, "current_drawdown": float(dd[-1]), "under_water": bool(dd[-1] < 0)}
        if found:
            peak, trough, recovery, depth, duration = min(found, key=lambda e: e[3])
            row.update({"max_drawdown": depth, "peak": dates[peak], "trough": dates[trough],
                        "recovery": dates[recovery] if recovery is not None else pd.NaT, "days_under_water": duration,
                        "longest_days": max(e[4] for e in found)})
        rows.append(row)
    return pd.DataFrame(rows, index=values.columns)


values = pd.read_csv("model_values.csv", parse_dates=["date"]).set_index("date")
table = drawdown_report(values)
print(table.to_string())

FINDINGS = {
    "growth_days": int(table.loc["growth", "days_under_water"]),
    "cautious_days": int(table.loc["cautious", "days_under_water"]),
    "longest": str(table["longest_days"].idxmax()),
    "under_water_now": int(table["under_water"].sum()),
    "growth_current": float(table.loc["growth", "current_drawdown"]),
    "headline": "maximum drawdown with time under water",
}
print(FINDINGS)
