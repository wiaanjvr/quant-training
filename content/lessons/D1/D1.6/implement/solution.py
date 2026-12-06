def construct_financial_ratios(sales, debt, equity, market_cap):
    """Construct two scale-aware fundamentals."""
    import math
    try:
        sales, debt, equity, market_cap = map(float, (sales, debt, equity, market_cap))
    except (TypeError, ValueError) as exc:
        raise ValueError("all features must be numeric") from exc
    if not all(math.isfinite(value) for value in (sales, debt, equity, market_cap)) or equity == 0 or market_cap == 0:
        raise ValueError("features must be finite and denominators non-zero")
    return {"debt_equity": debt / equity, "sales_to_market_cap": sales / market_cap}
