import math


def implement_e5_8(items, threshold=0.8):
    if not isinstance(items, (list, tuple)) or not items:
        raise ValueError("items must be a non-empty list")
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
        raise ValueError("threshold must be a number")
    threshold = float(threshold)
    if not math.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be between zero and one")
    clean = []
    for value in items:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("items must contain finite numbers")
        value = float(value)
        if not math.isfinite(value):
            raise ValueError("items must contain finite numbers")
        clean.append(value)
    score = sum(clean) / len(clean)
    passed = score >= threshold
    return {"score": score, "passed": passed, "count": len(clean),
            "review_required": (not passed) or len(clean) < 3}
