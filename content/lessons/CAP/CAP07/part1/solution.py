import math


def cap07_part1(scores):
    if not isinstance(scores, (list, tuple)) or not scores:
        raise ValueError("scores must be a non-empty list")
    clean = []
    for score in scores:
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(float(score)):
            raise ValueError("scores must be finite numbers")
        clean.append(float(score))
    mean = sum(clean) / len(clean)
    return {
        "count": len(clean),
        "mean": mean,
        "minimum": min(clean),
        "maximum": max(clean),
        "baseline_gap": mean - 0.70,
        "limitations": "Historical performance is not proof of future results; cost, drift and implementation change outcomes.",
    }
