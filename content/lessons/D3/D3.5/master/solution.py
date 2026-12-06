def early_stopping_selection(rounds, baseline_loss, maximum_gap):
    """Select the number of boosting rounds from validation."""
    if not rounds or maximum_gap < 0:
        raise ValueError("boosting curve and gap limit are invalid")
    curve = []
    seen = set()
    for record in rounds:
        if set(record) != {"round", "validation_loss", "train_loss"} or not isinstance(record["round"], int) or record["round"] in seen:
            raise ValueError("round records must be complete and unique")
        seen.add(record["round"])
        if float(record["validation_loss"]) < 0 or float(record["train_loss"]) < 0:
            raise ValueError("losses must be non-negative")
        curve.append({"round": record["round"], "validation_loss": float(record["validation_loss"]), "train_loss": float(record["train_loss"])})
    best = min(curve, key=lambda record: (record["validation_loss"], record["round"]))
    best_index = next(index for index, record in enumerate(curve) if record["round"] == best["round"])
    final = curve[-1]
    gap = final["validation_loss"] - final["train_loss"]
    decision = "research_candidate" if best["validation_loss"] < baseline_loss and gap <= maximum_gap else "baseline"
    return {"best": best, "patience": len(curve) - best_index - 1, "curve": curve, "final_gap": gap, "decision": decision}
