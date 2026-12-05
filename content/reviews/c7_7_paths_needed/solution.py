import math


def paths_needed(pilot_se, pilot_paths, target_se):
    """The smallest number of paths with a standard error at most target_se."""
    paths = max(1, math.floor(pilot_paths * (pilot_se / target_se) ** 2))
    while pilot_se * math.sqrt(pilot_paths / paths) > target_se:
        paths += 1
    return paths


def band(price, se, z=1.96):
    """The price less and plus z standard errors."""
    return (price - z * se, price + z * se)


print(paths_needed(0.31, 20_000, 0.05), band(97.42, 0.31))
