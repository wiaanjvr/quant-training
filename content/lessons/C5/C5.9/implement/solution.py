import math


def log_growth(position, probability, upside, downside):
    """Expected log wealth growth for one binary trial at the given position."""
    if position < 0:
        raise ValueError("position must be non-negative")
    if not 0 <= probability <= 1:
        raise ValueError("probability must be in [0, 1]")
    if upside <= 0:
        raise ValueError("upside must be positive")
    if not 0 < downside <= 1:
        raise ValueError("downside must be in (0, 1]")
    loss_multiplier = 1 - position * downside
    if loss_multiplier <= 0 and probability < 1:
        raise ValueError("the position reaches or exceeds ruin on a loss")
    if loss_multiplier <= 0:
        loss_term = 0.0
    else:
        loss_term = (1 - probability) * math.log(loss_multiplier)
    return float(probability * math.log1p(position * upside) + loss_term)


def kelly_size(probability, upside, downside, cap=1.0):
    """The long-only binary Kelly size, clipped to zero and the stated cap."""
    if not 0 <= probability <= 1:
        raise ValueError("probability must be in [0, 1]")
    if upside <= 0:
        raise ValueError("upside must be positive")
    if not 0 < downside <= 1:
        raise ValueError("downside must be in (0, 1]")
    if cap < 0:
        raise ValueError("cap must be non-negative")
    raw = probability / downside - (1 - probability) / upside
    return float(min(cap, max(0.0, raw)))


def fractional_size(full_size, fraction, cap=1.0):
    """A fraction of full Kelly, bounded by the position cap."""
    if full_size < 0:
        raise ValueError("full_size must be non-negative")
    if not 0 <= fraction <= 1:
        raise ValueError("fraction must be in [0, 1]")
    if cap < 0:
        raise ValueError("cap must be non-negative")
    return float(min(cap, fraction * full_size))


full = kelly_size(0.56, 0.12, 0.15, cap=0.10)
print("full capped:", full)
print("quarter Kelly:", fractional_size(kelly_size(0.56, 0.12, 0.15), 0.25, cap=0.10))
