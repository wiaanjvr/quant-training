def random_forest_vote(tree_probabilities, threshold=0.5):
    """Average tree probabilities before thresholding."""
    import math
    probabilities = [float(value) for value in tree_probabilities]
    if not probabilities or any(not math.isfinite(value) or not 0 <= value <= 1 for value in probabilities) or not 0 <= threshold <= 1:
        raise ValueError("probabilities and threshold must be valid")
    mean = sum(probabilities) / len(probabilities)
    return {"mean_probability": mean, "predicted_class": int(mean >= threshold)}
