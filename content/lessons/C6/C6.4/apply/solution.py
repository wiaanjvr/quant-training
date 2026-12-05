import numpy as np
import pandas as pd
from scipy import stats


def simulate_pnl(values, cov, note, horizon, n, rng):
    """Shares' and note's P&L in each of n normal scenarios over the horizon (the note matures at the horizon)."""
    holding_values = values.reindex(cov.index).to_numpy(dtype=float)
    factor = np.linalg.cholesky(cov.to_numpy(dtype=float))
    returns = np.sqrt(horizon) * rng.standard_normal((n, len(holding_values))) @ factor.T
    ratio = note["spot_ratio"] * (1 + returns[:, cov.index.get_loc(note["underlying"])])
    payoff = note["coupon"] + np.where(ratio >= note["barrier"], 1.0, ratio)
    return returns @ holding_values, note["notional"] * (payoff - note["price"])


def var(pnl, confidence):
    return float(-np.quantile(pnl, 1 - confidence))


returns = pd.read_csv("kaltenbach_returns.csv", parse_dates=["date"]).set_index("date")
cov = returns.cov()
values = pd.read_csv("kaltenbach_positions.csv").set_index("ticker")["value_eur"].reindex(cov.index).fillna(0.0)
note = {"underlying": "FNM", "notional": 2_000_000.0, "price": 1.035, "spot_ratio": 28.62 / 35.00, "coupon": 0.09,
        "barrier": 0.75}

shares, note_pnl = simulate_pnl(values, cov, note, 21, 400_000, np.random.default_rng(20261218))
total = shares + note_pnl
z99 = stats.norm.ppf(0.99)
linear = values.copy()
linear["FNM"] += note["notional"] * note["price"]

FINDINGS = {
    "shares_var99": var(shares, 0.99),
    "shares_parametric99": float(z99 * np.sqrt(values @ cov @ values) * np.sqrt(21)),
    "note_var95": var(note_pnl, 0.95),
    "note_var99": var(note_pnl, 0.99),
    "total_var95": var(total, 0.95),
    "total_var99": var(total, 0.99),
    "breach_probability": float(np.mean(note_pnl < note["notional"] * (note["coupon"] + 1.0 - note["price"]))),
    "linear_var99": float(z99 * np.sqrt(linear @ cov @ linear) * np.sqrt(21)),
}
FINDINGS["shortcut"] = "understates" if FINDINGS["linear_var99"] < FINDINGS["total_var99"] else "overstates"
for key, value in FINDINGS.items():
    print(f"{key:20s} {value:,.4f}" if isinstance(value, float) else f"{key:20s} {value}")
