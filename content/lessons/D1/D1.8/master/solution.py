def hyperparameter_governance(outer_folds, trial_budget, trials_run, seed, minimum_improvement):
    """Judge a tuning procedure by outer evidence."""
    if not outer_folds or not isinstance(trial_budget, int) or trial_budget < 1 or not isinstance(trials_run, int) or trials_run < 1:
        raise ValueError("search budget and completed trial count must be positive integers")
    reproducible = isinstance(seed, int) and not isinstance(seed, bool) and seed > 0
    selections = []
    improvements = []
    for fold in outer_folds:
        if set(fold) != {"trials", "outer_score", "baseline"} or not fold["trials"]:
            raise ValueError("outer fold record is malformed")
        if len(fold["trials"]) > trial_budget:
            raise ValueError("a fold contains more inner trials than the budget")
        ranked = []
        for trial in fold["trials"]:
            scores = [float(value) for value in trial["scores"]]
            ranked.append((sum(scores) / len(scores), str(trial["params"]), trial["params"]))
        _, _, params = sorted(ranked, key=lambda item: (-item[0], item[1]))[0]
        selections.append(params)
        improvements.append(float(fold["outer_score"]) - float(fold["baseline"]))
    mean = sum(improvements) / len(improvements)
    concentration = max(sum(str(params) == str(choice) for choice in selections) for params in selections) / len(selections)
    budget_ok = trials_run <= trial_budget
    decision = "research_candidate" if reproducible and budget_ok and mean > minimum_improvement else "baseline"
    return {"selected_params": selections, "mean_outer_improvement": mean, "selection_concentration": concentration, "budget_ok": budget_ok, "reproducible": reproducible, "decision": decision}
