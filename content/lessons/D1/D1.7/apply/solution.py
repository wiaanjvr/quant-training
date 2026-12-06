def selection_frequency(fold_selections, minimum_fraction):
    """Measure shortlist stability across folds."""
    if not fold_selections or not 0 < minimum_fraction <= 1:
        raise ValueError("folds and stability threshold are invalid")
    counts = {}
    for fold in fold_selections:
        if not isinstance(fold, list) or not fold or len(set(fold)) != len(fold):
            raise ValueError("each fold needs a unique non-empty selection list")
        if any(not isinstance(name, str) or not name for name in fold):
            raise ValueError("feature names must be non-empty text")
        for name in fold:
            counts[name] = counts.get(name, 0) + 1
    fractions = {name: count / len(fold_selections) for name, count in counts.items()}
    return {"frequencies": {name: fractions[name] for name in sorted(fractions)}, "stable": sorted(name for name, fraction in fractions.items() if fraction >= minimum_fraction), "folds": len(fold_selections)}
