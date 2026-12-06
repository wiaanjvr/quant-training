def lasso_selection_update(features, penalty, l1_ratio):
    """Update a small correlated feature set."""
    import math
    if not isinstance(features, dict) or not features or penalty < 0 or not 0 <= l1_ratio <= 1:
        raise ValueError("feature update settings are invalid")
    coefficients = {}
    for name, values in features.items():
        if set(values) != {"signal", "x_square"}:
            raise ValueError("feature record needs signal and x_square")
        signal = float(values["signal"])
        x_square = float(values["x_square"])
        if not math.isfinite(signal) or x_square <= 0 or not math.isfinite(x_square):
            raise ValueError("feature quantities are invalid")
        threshold = float(penalty) * float(l1_ratio)
        shrunk = 0.0 if abs(signal) <= threshold else math.copysign(abs(signal) - threshold, signal)
        coefficients[name] = shrunk / (x_square + float(penalty) * (1 - float(l1_ratio)))
    return {"coefficients": {name: coefficients[name] for name in sorted(coefficients)}, "selected": sorted(name for name, value in coefficients.items() if value != 0)}
