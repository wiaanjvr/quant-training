def classifier_bakeoff_decision(comparisons, calibration_error, interpretability_clear):
    """Model choice for the the classifier bake-off project."""
    if not comparisons or calibration_error<0 or not isinstance(interpretability_clear,bool): raise ValueError("evidence")
    eligible={name:v for name,v in comparisons.items() if v["gap"]>2*v["se"] and calibration_error<=.05 and interpretability_clear}
    chosen=max(eligible,key=lambda x:eligible[x]["gap"]) if eligible else "baseline"
    return {"decision":chosen,"refusal":"A model with unclear reasons, weak calibration or improvement within fold noise is refused.","limitations":"One historical panel and a small number of folds cannot prove future downgrade prediction or justify autonomous decisions."}
