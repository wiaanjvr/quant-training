def select_boosting_library(libraries, baseline_folds, common_trial_budget, minimum_gain, maximum_standard_error):
    """Choose a boosted-tree engine under the full evidence boundary."""
    import math
    if not isinstance(libraries, dict) or not libraries or not baseline_folds or common_trial_budget < 1 or maximum_standard_error < 0:
        raise ValueError("boosting bake-off settings are invalid")
    evaluated = {}
    for name, record in libraries.items():
        if set(record) != {"fold_scores", "trial_count", "categorical_safe", "runtime_seconds"} or len(record["fold_scores"]) != len(baseline_folds):
            raise ValueError("library record is malformed")
        gaps = [float(score) - float(base) for score, base in zip(record["fold_scores"], baseline_folds)]
        mean = sum(gaps) / len(gaps)
        sd = math.sqrt(sum((gap - mean) ** 2 for gap in gaps) / (len(gaps) - 1)) if len(gaps) > 1 else 0.0
        se = sd / math.sqrt(len(gaps))
        eligible = bool(record["categorical_safe"]) and int(record["trial_count"]) == common_trial_budget and mean >= minimum_gain and se <= maximum_standard_error
        evaluated[name] = {"mean_gap": mean, "standard_error": se, "runtime_seconds": float(record["runtime_seconds"]), "categorical_safe": bool(record["categorical_safe"]), "budget_ok": int(record["trial_count"]) == common_trial_budget, "eligible": eligible}
    eligible_names = [name for name, item in evaluated.items() if item["eligible"]]
    chosen = min(eligible_names, key=lambda name: (evaluated[name]["runtime_seconds"], -evaluated[name]["mean_gap"], name)) if eligible_names else "baseline"
    refused = sorted(set(libraries) - set(eligible_names))
    return {"candidates": evaluated, "chosen": chosen, "refused": refused, "decision": "research_candidate" if eligible_names else "baseline"}
