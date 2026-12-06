def quality_feature_contract(debt_equity, roe, payout_cover, available_on, decision_date):
    """Quarterly feature contract for the stock classification models project."""
    import math
    nums=list(map(float,(debt_equity,roe,payout_cover)))
    if not all(math.isfinite(x) for x in nums) or str(available_on)>str(decision_date): raise ValueError("point-in-time features")
    return {"features":{"debt_equity":nums[0],"roe":nums[1],"payout_cover":nums[2]},"as_of":str(decision_date)}
