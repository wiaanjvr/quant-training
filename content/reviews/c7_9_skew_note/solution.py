def skew_points(smile, spot):
    """Implied volatility at the strike nearest 90% of spot less that nearest 110%, in volatility points."""
    low = min(smile, key=lambda strike: abs(strike - 0.9 * spot))
    high = min(smile, key=lambda strike: abs(strike - 1.1 * spot))
    return 100 * (smile[low] - smile[high])


def steepened(old_points, new_points, threshold=0.5):
    """True when the skew rose by more than `threshold` points."""
    return new_points - old_points > threshold


smile = {75_800: 0.241, 80_000: 0.220, 84_200: 0.203, 88_400: 0.189, 92_600: 0.178}
points = skew_points(smile, 84_200)
print(round(points, 2), steepened(5.1, points))
