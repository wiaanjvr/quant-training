def sigmoid_and_log_loss(log_odds):
    """Translate a log-odds score and calculate cross-entropy."""
    import math
    score = float(log_odds)
    if not math.isfinite(score):
        raise ValueError("log_odds must be finite")
    probability = 1.0 / (1.0 + math.exp(-score)) if score >= 0 else math.exp(score) / (1.0 + math.exp(score))
    return {"probability": probability, "correct_class_loss": -math.log(probability), "wrong_class_loss": -math.log(1.0 - probability)}
