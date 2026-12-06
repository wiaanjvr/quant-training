def single_neuron(features, weights, bias):
    if len(features) != len(weights) or not features:
        raise ValueError("feature and weight dimensions must match and be non-empty")
    try:
        logit = sum(float(x) * float(w) for x, w in zip(features, weights)) + float(bias)
    except (TypeError, ValueError):
        raise ValueError("finite numeric inputs required") from None
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in features + list(weights)):
        raise ValueError("finite numeric inputs required")
    if not all(abs(value) != float("inf") for value in (logit, float(bias))) or str(logit) == "nan":
        raise ValueError("finite numeric inputs required")
    if logit >= 0:
        probability = 1 / (1 + __import__("math").exp(-logit))
    else:
        exp_logit = __import__("math").exp(logit)
        probability = exp_logit / (1 + exp_logit)
    return {"logit": logit, "probability": probability}

def score_profit_warnings(rows, weights, bias):
    if not isinstance(rows, list) or not rows:
        raise ValueError("rows must be non-empty")
    out = []
    seen_ids = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("company_id"), str) or not row["company_id"].strip():
            raise ValueError("each row needs a company_id")
        if row["company_id"] in seen_ids:
            raise ValueError("company_id values must be unique")
        seen_ids.add(row["company_id"])
        scored = single_neuron(row.get("features"), weights, bias)
        out.append({"company_id": row["company_id"], **scored, "flag_for_review": scored["probability"] >= 0.7})
    return {"rows": out, "baseline": "human review queue"}

def audit_warning_network(rows, weights, bias, minimum_review_score):
    if not 0 <= float(minimum_review_score) <= 1:
        raise ValueError("minimum_review_score must be in [0, 1]")
    scored = score_profit_warnings(rows, weights, bias)
    for row in scored["rows"]:
        row["flag_for_review"] = row["probability"] >= float(minimum_review_score)
    return {"rows": scored["rows"], "review_threshold": float(minimum_review_score),
            "model": "single_layer_minature", "limitations": "a probability is triage, not proof of a warning or client action"}
