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
