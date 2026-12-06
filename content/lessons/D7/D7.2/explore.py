import math

def loss_report(actual, predicted, kind="mse", delta=0.1):
    """Loss report with explicit validation."""
    if len(actual) != len(predicted) or not actual:
        raise ValueError("actual and predicted must be non-empty and equal length")
    if delta <= 0:
        raise ValueError("delta must be positive")
    losses = []
    gradients = []
    for y, p in zip(actual, predicted):
        y, p = float(y), float(p)
        if kind == "mse":
            r = p-y; losses.append(r*r); gradients.append(2*r)
        elif kind == "huber":
            r = p-y; a = abs(r)
            losses.append(.5*r*r if a <= delta else delta*(a-.5*delta))
            gradients.append(r if a <= delta else math.copysign(delta,r))
        elif kind == "quantile":
            r = y-p; q = .8; losses.append(max(q*r,(q-1)*r)); gradients.append(-q if r >= 0 else 1-q)
        else: raise ValueError("kind must be mse, huber or quantile")
    mean = sum(losses)/len(losses); grad = sum(gradients)/len(gradients)
    return {"mean": mean, "largest": max(losses), "mean_gradient": grad, "kind": kind}

example_args = ([0.1, 0.2], [0.3, -0.1])

print("Demo loaded. The function runs, but no experiment variables have been created.")
