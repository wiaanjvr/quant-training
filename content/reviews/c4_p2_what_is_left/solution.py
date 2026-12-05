import math


def leftover(funds):
    """Each fund's residual volatility and the approximate standard error of its alpha."""
    out = {}
    for name, f in funds.items():
        residual = f["vol"] * math.sqrt(1 - f["r2"])
        out[name] = {"residual_vol": residual, "alpha_se": residual / math.sqrt(f["years"])}
    return out
