def cross_validation_evidence(folds, minimum_gap, risk_multiplier):
    """Combine fold evidence without hiding dependence."""
    import math
    if not folds or risk_multiplier < 0:
        raise ValueError("folds must be non-empty and risk multiplier non-negative")
    gaps = []
    chronology_ok = True
    grouped_ok = True
    for fold in folds:
        if set(fold) != {"candidate", "baseline", "train_end", "test_start", "company_overlap"}:
            raise ValueError("fold record is malformed")
        if len(fold["candidate"]) != len(fold["baseline"]) or not fold["candidate"]:
            raise ValueError("candidate and baseline folds must align")
        chronology_ok = chronology_ok and str(fold["test_start"]) > str(fold["train_end"])
        grouped_ok = grouped_ok and not bool(fold["company_overlap"])
        for candidate, baseline in zip(fold["candidate"], fold["baseline"]):
            gaps.append(float(candidate) - float(baseline))
    mean = sum(gaps) / len(gaps)
    sd = math.sqrt(sum((gap - mean) ** 2 for gap in gaps) / (len(gaps) - 1)) if len(gaps) > 1 else 0.0
    se = sd / math.sqrt(len(gaps))
    decision = "research_candidate" if chronology_ok and grouped_ok and mean > minimum_gap and mean - risk_multiplier * se > 0 else "baseline"
    return {"folds": len(folds), "paired_gaps": gaps, "mean_gap": mean, "gap_sd": sd, "standard_error": se, "chronology_ok": chronology_ok, "grouped_ok": grouped_ok, "decision": decision}
