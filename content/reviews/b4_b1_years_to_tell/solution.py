from scipy import stats


def years_to_tell(fee, tracking_error, power=0.8, level=0.05):
    """Years of record for the given power to detect an annual edge equal to the fee, two-sided."""
    return float(((stats.norm.ppf(1 - level / 2) + stats.norm.ppf(power)) * tracking_error / fee) ** 2)


for fee, te in ((0.005, 0.02), (0.01, 0.04), (0.02, 0.06)):
    print(fee, te, round(years_to_tell(fee, te), 1))
