def dense_forward(inputs, weights, bias, activation="relu"):
    """Dense forward with explicit validation."""
    if len(inputs) != len(weights):
        raise ValueError("inputs and weights must have the same length")
    if not weights:
        raise ValueError("at least one feature is required")
    if activation not in {"relu", "identity"}:
        raise ValueError("activation must be relu or identity")
    x = [float(v) for v in inputs]
    w = [float(v) for v in weights]
    logit = sum(a * b for a, b in zip(x, w)) + float(bias)
    output = max(0.0, logit) if activation == "relu" else logit
    return {"logit": logit, "output": output, "class": int(logit >= 0.0), "threshold_margin": abs(logit)}

example_args = ([0.8, 0.3], [0.6, -0.4], 0.1)

print("Demo loaded. The function runs, but no experiment variables have been created.")
