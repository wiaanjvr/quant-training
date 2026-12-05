import math
from statistics import NormalDist

import pandas as pd


def _wilson_lower(successes, trials, confidence):
    value_s = float(successes)
    value_n = float(trials)
    if not math.isfinite(value_s) or not math.isfinite(value_n):
        raise ValueError("counts must be finite")
    if value_n <= 0 or int(value_s) != value_s or int(value_n) != value_n:
        raise ValueError("trials must be positive integers and successes must be an integer")
    if not 0 <= value_s <= value_n:
        raise ValueError("successes must be from zero to trials")
    p = value_s / value_n
    z = NormalDist().inv_cdf((1 + confidence) / 2)
    return (
        p
        + z * z / (2 * value_n)
        - z * math.sqrt(p * (1 - p) / value_n + z * z / (4 * value_n * value_n))
    ) / (1 + z * z / value_n)


def _kelly(probability, upside, downside):
    return max(0.0, probability / downside - (1 - probability) / upside)


def sizing_policy(records, max_position, max_portfolio_loss, kelly_fraction=0.25, confidence=0.90):
    """Apply lower-bound fractional Kelly and the mandate controls to every idea row."""
    required = ["successes", "trials", "upside", "downside"]
    if not isinstance(records, pd.DataFrame) or any(name not in records.columns for name in required):
        raise ValueError("records must be a DataFrame with successes, trials, upside and downside")
    if not records.index.is_unique:
        raise ValueError("idea names must be unique")
    if max_position < 0 or max_portfolio_loss < 0:
        raise ValueError("position and loss limits must be non-negative")
    if not 0 <= kelly_fraction <= 1 or not 0 < confidence < 1:
        raise ValueError("kelly_fraction and confidence must be in their allowed ranges")

    rows = []
    for _, row in records.iterrows():
        upside = float(row["upside"])
        downside = float(row["downside"])
        if not math.isfinite(upside) or upside <= 0 or not math.isfinite(downside) or not 0 < downside <= 1:
            raise ValueError("upside must be positive and downside must be in (0, 1]")
        lower = _wilson_lower(row["successes"], row["trials"], confidence)
        hit_rate = float(row["successes"]) / float(row["trials"])
        point = _kelly(hit_rate, upside, downside)
        robust = _kelly(lower, upside, downside)
        if robust == 0:
            recommended = 0.0
            binding = "no_edge"
        else:
            candidates = [
                kelly_fraction * robust,
                max_position,
                max_portfolio_loss / downside,
            ]
            chosen = min(range(3), key=candidates.__getitem__)
            recommended = candidates[chosen]
            binding = ("kelly", "position", "loss_budget")[chosen]
        rows.append(
            {
                "hit_rate": hit_rate,
                "lower_hit_rate": lower,
                "point_kelly": point,
                "lower_kelly": robust,
                "recommended": recommended,
                "binding": binding,
            }
        )
    return pd.DataFrame(
        rows,
        index=records.index,
        columns=[
            "hit_rate",
            "lower_hit_rate",
            "point_kelly",
            "lower_kelly",
            "recommended",
            "binding",
        ],
    )


records = pd.DataFrame(
    {
        "idea": ["Tamar House", "Oris Logistics", "Vesper Services"],
        "successes": [40, 28, 24],
        "trials": [60, 40, 60],
        "upside": [0.12, 0.12, 0.12],
        "downside": [0.15, 0.15, 0.15],
    }
).set_index("idea")

policy = sizing_policy(records, 0.15, 0.03)
largest = policy["recommended"].idxmax()
FINDINGS = {
    "tamar_size": float(policy.loc["Tamar House", "recommended"]),
    "oris_size": float(policy.loc["Oris Logistics", "recommended"]),
    "zero_ideas": int((policy["recommended"] == 0).sum()),
    "largest": largest,
    "advice": (
        "Quarter lower-bound Kelly, rather than certainty, sets the two investable ideas at modest sizes. "
        "The result remains conditional on comparable decisions and stable payoffs, so it is a risk policy "
        "and not a forecast of investment returns."
    ),
}

report = f"""# Position sizing policy

## Method

I applied a two-sided Wilson lower bound to each idea's historical hit rate, calculated binary Kelly at the
point rate and at that lower bound, then took one quarter of the lower-bound size. The recommendation is the
smallest of that fractional Kelly size, the 15% mandate cap and the position implied by a 3% portfolio-loss
budget. Ties are resolved in that stated order, and a non-positive lower edge produces zero.

## Results

Tamar House is sized at {FINDINGS["tamar_size"]:.6f}, or {FINDINGS["tamar_size"]:.4%} of capital. Oris Logistics
is sized at {FINDINGS["oris_size"]:.6f}, or {FINDINGS["oris_size"]:.4%}. Vesper Services has a zero recommendation
because its lower hit rate does not cover the stated loss, and Oris is the largest recommended position.
These figures use the same counts, payoffs and controls for every row.

## Limitations

The method assumes the historical calls are comparable, independent and representative, and that 12% upside and
15% downside remain applicable. Wilson uncertainty addresses sampling error in a hit rate, not changing markets,
selection bias, correlated ideas, liquidity or an underestimated loss. The sizes are modelled policy controls,
not expected returns or guarantees, and the three single-idea recommendations do not establish that their losses
are safe when combined in one portfolio.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)

print(policy)
