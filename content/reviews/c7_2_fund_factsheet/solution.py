def fund_rate_risk(value, modified, convexity, shift):
    """DV01 and the first- and second-order change in value for a yield change of shift."""
    return {
        "dv01": modified * value * 0.0001,
        "first_order": -modified * shift * value,
        "second_order": (-modified * shift + 0.5 * convexity * shift**2) * value,
    }


print(fund_rate_risk(2_400_000, 6.8, 61, 0.005))
print(fund_rate_risk(2_400_000, 6.8, 61, -0.005))
