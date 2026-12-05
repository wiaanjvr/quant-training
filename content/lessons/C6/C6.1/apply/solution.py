import numpy as np
import pandas as pd


def volatility_panel(levels):
    """Full-history, 63-day, 21-day and EWMA (0.94) volatility, annualised, on each return date."""
    returns = levels.pct_change().iloc[1:]
    return pd.DataFrame({
        "full_history": returns.expanding(2).std() * np.sqrt(252),
        "rolling_63": returns.rolling(63).std() * np.sqrt(252),
        "rolling_21": returns.rolling(21).std() * np.sqrt(252),
        "ewma": np.sqrt(252 * returns.pow(2).ewm(alpha=1 - 0.94, adjust=False).mean()),
    })


def days_to_reach(panel, start, level):
    """Rows from `start` (day 1) until each column first reaches `level`; None if it never does."""
    later = panel.loc[start:]
    out = {}
    for column in panel.columns:
        hits = np.flatnonzero(later[column].to_numpy() >= level)
        out[column] = int(hits[0]) + 1 if len(hits) else None
    return out


levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
regimes = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
returns = levels.pct_change().iloc[1:]
panel = volatility_panel(levels)
reached = days_to_reach(panel, "2025-10-13", 0.20)

labels = regimes.reindex(returns.index)
runs = (labels != labels.shift()).cumsum()
spell = returns[runs == runs.loc["2025-10-13"]]
squared_autocorr = (returns ** 2).autocorr(1)

FINDINGS = {
    "friday_full": panel.loc["2025-10-10", "full_history"],
    "friday_ewma": panel.loc["2025-10-10", "ewma"],
    "friday_full_log": np.log1p(returns).loc[:"2025-10-10"].std() * np.sqrt(252),
    "storm_full": panel.loc["2025-10-24", "full_history"],
    "storm_ewma": panel.loc["2025-10-24", "ewma"],
    "spell_volatility": spell.std() * np.sqrt(252),
    "ewma_days": reached["ewma"],
    "rolling_63_days": reached["rolling_63"],
    "squared_autocorr": squared_autocorr,
    "clustering": bool(abs(squared_autocorr) > 1.96 / np.sqrt(len(returns))),
    "pack": "EWMA alongside the full history",
}
print(f"spell: {spell.index[0].date()} to {spell.index[-1].date()}, {len(spell)} days")
print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in FINDINGS.items()})
