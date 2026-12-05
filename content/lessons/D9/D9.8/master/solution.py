import math


def model_card_model_explainability_shap_and_feature_importance(candidate, baseline, seed):
    if (
        isinstance(candidate, bool)
        or isinstance(baseline, bool)
        or not isinstance(candidate, (int, float))
        or not isinstance(baseline, (int, float))
        or not math.isfinite(float(candidate))
        or not math.isfinite(float(baseline))
        or not 0 <= candidate <= 1
        or not 0 <= baseline <= 1
    ):
        raise ValueError("candidate and baseline must be finite scores from 0 to 1")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed <= 0:
        raise ValueError("seed must be a positive integer")
    difference = float(candidate) - float(baseline)
    return {
        "candidate": float(candidate),
        "baseline": float(baseline),
        "difference": difference,
        "beats_baseline": difference > 1e-12,
        "seed": seed,
        "limitations": "A historical score is not proof of future performance; costs, market regime and implementation uncertainty remain.",
    }
