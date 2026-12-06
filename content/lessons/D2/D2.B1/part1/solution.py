def dividend_design_row(payout_cover, debt_equity, cash_conversion, sector, reference_sector):
    """Point-in-time design row for the the dividend-cut early warning project."""
    import math
    nums=list(map(float,(payout_cover,debt_equity,cash_conversion)))
    if not all(math.isfinite(x) for x in nums) or not sector or not reference_sector or sector==reference_sector: raise ValueError("feature row")
    return {"features":[1.]+nums+[1.],"sector":sector,"reference_sector":reference_sector}
