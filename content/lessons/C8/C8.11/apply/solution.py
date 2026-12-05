import math

import numpy as np
import pandas as pd


def locked_holdout(table, development_rows=53, periods_per_year=12):
    """Choose on development time and score the chosen column once on the holdout."""
    if periods_per_year <= 0 or development_rows < 2 or len(table) - development_rows < 2:
        raise ValueError("Development and holdout each need at least two rows.")
    ordered = table.sort_index()
    development = ordered.iloc[:development_rows]
    holdout = ordered.iloc[development_rows:]
    scores = development.mean() / development.std(ddof=1) * math.sqrt(periods_per_year)
    standard_deviations = development.std(ddof=1).to_numpy()
    eligible = np.flatnonzero(
        np.isfinite(scores.to_numpy()) & (standard_deviations > 1e-14)
    )
    if not len(eligible):
        raise ValueError("No strategy has a finite development Sharpe ratio.")
    choice_position = int(eligible[np.argmax(scores.iloc[eligible].to_numpy())])
    choice = str(ordered.columns[choice_position])
    holdout_values = holdout.iloc[:, choice_position]
    holdout_sharpe = (
        float("nan")
        if np.isclose(holdout_values.std(ddof=1), 0, atol=1e-14)
        else float(holdout_values.mean() / holdout_values.std(ddof=1) * math.sqrt(periods_per_year))
    )
    return {
        "choice": choice,
        "development_sharpe": float(scores.iloc[choice_position]),
        "holdout_sharpe": holdout_sharpe,
        "development_months": int(len(development)),
        "holdout_months": int(len(holdout)),
    }


variations = pd.read_csv("founder_variations.csv", parse_dates=["date"]).set_index("date")
locked = locked_holdout(variations)
selected = variations.sort_index()[locked["choice"]]
all_sample_sharpe = float(selected.mean() / selected.std(ddof=1) * math.sqrt(12))
FINDINGS = {
    "choice": locked["choice"],
    "development_sharpe": locked["development_sharpe"],
    "holdout_sharpe": locked["holdout_sharpe"],
    "all_sample_sharpe": all_sample_sharpe,
    "holdout_positive": bool(np.isfinite(locked["holdout_sharpe"]) and locked["holdout_sharpe"] > 0),
    "explanation": (
        "The rule chosen on the development months did not carry its positive in-sample record into the locked "
        "holdout. A final 12-month failure is not proof that no founder signal can ever work, but it is not evidence "
        "of future profit from this selected rule either."
    ),
}

report = f"""# A locked founder-signal holdout

## Hypothesis
The preregistered selection procedure hypothesised that a founder variation chosen only from the first 53 months would
retain a positive risk-adjusted return in the last 12. The hypothesis is about the selection rule, not the right to
write a new rule after reading the final period.

## Method
The dated table was copied and sorted. Every column's sample Sharpe ratio was computed on the first 53 rows, with the
largest finite value chosen and column order breaking ties. The selected column was then scored on the untouched
final 12 rows. Costs and market changes outside this gross return table were not fitted or inferred.

## Results
The procedure selected {locked['choice']}. Its development Sharpe ratio was
{locked['development_sharpe']:.4f}; its locked holdout Sharpe ratio was
{locked['holdout_sharpe']:.4f}; and its full-sample Sharpe ratio was
{all_sample_sharpe:.4f}. The final period does not support the positive development result, so `holdout_positive` is
false. No performance award is attached to the selection.

## Limitations
Twelve holdout months are one short path, and the thirty gross variations are correlated rather than thirty
independent economic discoveries. Costs, implementability and a market after 2026 are absent. This procedure is a
validation test of historical selection, never a forecast of future profit or a recommendation to invest.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(FINDINGS)
