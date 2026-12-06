def partial_dependence_curve(grid):
    """Average a model grid into PDP and retain ICE variation."""
    import math
    if not isinstance(grid, list) or not grid:
        raise ValueError("grid must be a non-empty list")
    curve = []
    for point in grid:
        if set(point) != {"feature_value", "predictions", "in_support"} or not point["predictions"]:
            raise ValueError("each point needs feature value, predictions and support")
        predictions = [float(value) for value in point["predictions"]]
        if not all(math.isfinite(value) and 0 <= value <= 1 for value in predictions) or not isinstance(point["in_support"], bool):
            raise ValueError("predictions must be finite probabilities and support boolean")
        mean = sum(predictions) / len(predictions)
        sd = math.sqrt(sum((value - mean) ** 2 for value in predictions) / len(predictions))
        curve.append({"feature_value": float(point["feature_value"]), "pdp": mean, "ice_sd": sd, "in_support": point["in_support"]})
    return curve
