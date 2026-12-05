import math
from statistics import NormalDist


def wilson_lower(successes, trials, confidence=0.90):
    """Lower end of a two-sided Wilson interval for a binomial hit rate."""
    if not isinstance(successes, int) or not isinstance(trials, int):
        raise ValueError("successes and trials must be integers")
    if trials <= 0 or not 0 <= successes <= trials:
        raise ValueError("trials must be positive and successes must be from zero to trials")
    if not 0 < confidence < 1:
        raise ValueError("confidence must be in (0, 1)")
    p = successes / trials
    z = NormalDist().inv_cdf((1 + confidence) / 2)
    z2 = z * z
    return float(
        (
            p
            + z2 / (2 * trials)
            - z * math.sqrt(p * (1 - p) / trials + z2 / (4 * trials * trials))
        )
        / (1 + z2 / trials)
    )


def position_recommendation(
    successes,
    trials,
    upside,
    downside,
    max_position,
    max_portfolio_loss,
    kelly_fraction=0.25,
    confidence=0.90,
):
    """A lower-bound fractional-Kelly size after mandate and loss-budget controls."""
    if upside <= 0 or not 0 < downside <= 1:
        raise ValueError("upside must be positive and downside must be in (0, 1]")
    if max_position < 0 or max_portfolio_loss < 0:
        raise ValueError("position and portfolio-loss limits must be non-negative")
    if not 0 <= kelly_fraction <= 1:
        raise ValueError("kelly_fraction must be in [0, 1]")
    lower = wilson_lower(successes, trials, confidence)
    hit_rate = successes / trials
    point = max(0.0, hit_rate / downside - (1 - hit_rate) / upside)
    robust = max(0.0, lower / downside - (1 - lower) / upside)
    if robust == 0:
        recommended = 0.0
        binding = "no_edge"
    else:
        candidates = [
            kelly_fraction * robust,
            max_position,
            max_portfolio_loss / downside,
        ]
        chosen = min(range(3), key=candidates.__getitem__)
        recommended = float(candidates[chosen])
        binding = ("kelly", "position", "loss_budget")[chosen]
    return {
        "hit_rate": float(hit_rate),
        "lower_hit_rate": lower,
        "point_kelly": float(point),
        "lower_kelly": float(robust),
        "recommended": float(recommended),
        "binding": binding,
    }


print(
    position_recommendation(
        40, 60, 0.12, 0.15, max_position=0.15, max_portfolio_loss=0.03
    )
)
