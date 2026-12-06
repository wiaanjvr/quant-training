def choose_complexity_from_curves(candidates, tolerance):
    """Choose complexity with a simplicity tie-breaker."""
    import math
    if not isinstance(candidates, list) or not candidates or tolerance < 0:
        raise ValueError("candidates must be non-empty and tolerance non-negative")
    summaries = []
    for candidate in candidates:
        required = {"name", "complexity", "train_loss", "validation_losses"}
        if not isinstance(candidate, dict) or set(candidate) != required or not candidate["validation_losses"]:
            raise ValueError("candidate curve record is malformed")
        losses = [float(value) for value in candidate["validation_losses"]]
        if any(value < 0 for value in losses) or float(candidate["train_loss"]) < 0:
            raise ValueError("losses must be non-negative")
        mean = sum(losses) / len(losses)
        sd = math.sqrt(sum((value - mean) ** 2 for value in losses) / (len(losses) - 1)) if len(losses) > 1 else 0.0
        summaries.append((mean, float(candidate["complexity"]), candidate["name"], float(candidate["train_loss"]), sd))
    best_mean = min(item[0] for item in summaries)
    close = [item for item in summaries if item[0] <= best_mean + tolerance]
    chosen = min(close, key=lambda item: (item[1], item[0], item[2]))
    return {"chosen": chosen[2], "mean_loss": chosen[0], "train_loss": chosen[3], "validation_sd": chosen[4], "comparison_count": len(summaries)}
