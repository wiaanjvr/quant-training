def select_pruned_tree_rule(candidates, minimum_required_leaf, baseline_loss, tolerance):
    """Choose a validated tree complexity."""
    import math
    if not candidates or minimum_required_leaf < 1 or tolerance < 0:
        raise ValueError("tree selection settings are invalid")
    summaries = []
    for candidate in candidates:
        if set(candidate) != {"depth", "min_leaf", "validation_losses", "tree_root", "leaf_sizes"} or not candidate["validation_losses"]:
            raise ValueError("tree candidate is malformed")
        if any(int(size) < minimum_required_leaf for size in candidate["leaf_sizes"]):
            continue
        losses = [float(value) for value in candidate["validation_losses"]]
        summaries.append({"depth": int(candidate["depth"]), "min_leaf": int(candidate["min_leaf"]), "mean_loss": sum(losses) / len(losses), "tree_root": candidate["tree_root"], "leaf_sizes": candidate["leaf_sizes"]})
    if not summaries:
        raise ValueError("no candidate satisfies the leaf policy")
    best = min(item["mean_loss"] for item in summaries)
    chosen = min((item for item in summaries if item["mean_loss"] <= best + tolerance), key=lambda item: (item["depth"], -item["min_leaf"], item["tree_root"]))
    return {"chosen": chosen, "mean_loss": chosen["mean_loss"], "path": summaries, "decision": "review_candidate" if chosen["mean_loss"] < baseline_loss else "baseline"}
