import math


def analyze_model_explainability_shap_and_feature_importance(values):
    if not isinstance(values, (list, tuple)):
        raise ValueError("values must be a list or tuple")
    if not values:
        raise ValueError("at least one observation is required")
    clean = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("all observations must be finite numbers")
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("all observations must be finite numbers")
        clean.append(number)
    mean = sum(clean) / len(clean)
    return {"mean": mean, "spread": max(clean) - min(clean)}
