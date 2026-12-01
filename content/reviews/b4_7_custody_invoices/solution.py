from scipy import stats


def fee_terms(assets_m, fees):
    """Fixed monthly charge and rate in basis points of assets, from a regression of fees on assets."""
    fit = stats.linregress(assets_m, fees)
    return {"fixed": fit.intercept, "rate_bp": fit.slope / 100, "rate_se_bp": fit.stderr / 100, "r2": fit.rvalue**2}


assets = [842, 861, 875, 868, 890, 912, 905, 931, 948, 940, 963, 987]
fees = [9955, 10062, 10262, 10240, 10378, 10611, 10591, 10753, 10998, 10870, 11156, 11356]
print(fee_terms(assets, fees))
