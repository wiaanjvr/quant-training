# The Abiodun family's savings rate: funding_chance, objective, objective_slope, stationary_rates, best_rate,
# then BEST_RATE, WORST_RATE and CHANCE_ONLY_RATE, to Camille's specification.
import numpy as np

S50, WIDTH = 0.15, 0.03
TRADE_OFF = 2.0
S_MAX = 0.35


def funding_chance(s, s50, width):
    """Research's logistic chance-of-funding curve: an even chance at s50, steepness set by width."""
    return 1 / (1 + np.exp(-(np.asarray(s, dtype=float) - s50) / width))


def objective(s, s50, width, trade_off):
    """U(s) = p(s) - lambda s: the chance of funding both goals, less what saving costs, in units of chance."""
    return funding_chance(s, s50, width) - trade_off * s


def objective_slope(s, s50, width, trade_off):
    """U'(s) = p(1 - p)/w - lambda, from the chain rule through the logistic."""
    p = funding_chance(s, s50, width)
    return p * (1 - p) / width - trade_off


def stationary_rates(s50, width, trade_off):
    """Every rate with U'(s) = 0, classified by the sign of U''(s) = p(1 - p)(1 - 2p)/w^2.

    U'(s) = 0 means p(1 - p) = lambda w, so p = (1 +- sqrt(1 - 4 lambda w))/2, and s = s50 + w ln(p/(1 - p))."""
    k = trade_off * width
    if k <= 0 or k > 0.25:
        return []
    if k == 0.25:
        return [(float(s50), "inconclusive")]
    root = np.sqrt(1 - 4 * k)
    points = []
    for p in ((1 - root) / 2, (1 + root) / 2):
        rate = float(s50 + width * np.log(p / (1 - p)))
        points.append((rate, "minimum" if p < 0.5 else "maximum"))
    return points


def best_rate(s50, width, trade_off, s_max):
    """The rate in [0, s_max] with the largest U: the local maximum if it lies inside, or an end of the range."""
    candidates = [0.0, float(s_max)]
    for rate, kind in stationary_rates(s50, width, trade_off):
        if kind == "maximum" and 0 <= rate <= s_max:
            candidates.append(rate)
    return max(candidates, key=lambda s: objective(s, s50, width, trade_off))


points = stationary_rates(S50, WIDTH, TRADE_OFF)
BEST_RATE = best_rate(S50, WIDTH, TRADE_OFF, S_MAX)
WORST_RATE = [rate for rate, kind in points if kind == "minimum"][0]
CHANCE_ONLY_RATE = best_rate(S50, WIDTH, 0.0, S_MAX)

for rate, kind in points:
    print(f"{kind:8} s = {rate:.4f}  chance {float(funding_chance(rate, S50, WIDTH)):.1%}  U = {float(objective(rate, S50, WIDTH, TRADE_OFF)):+.4f}")
print(f"Best {BEST_RATE:.4f}, worst {WORST_RATE:.4f}, chance only {CHANCE_ONLY_RATE:.2f}")
