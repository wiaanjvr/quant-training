import math


def review_e6_8_ai_commentary_generation(values):
    if not isinstance(values, (list, tuple)) or not values:
        raise ValueError("values must be a non-empty list")
    clean = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("values must be finite numbers")
        value = float(value)
        if not math.isfinite(value):
            raise ValueError("values must be finite numbers")
        clean.append(value)
    return {"mean":sum(clean)/len(clean), "minimum":min(clean),
            "maximum":max(clean), "reviewed":True}
