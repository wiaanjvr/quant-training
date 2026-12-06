def fit_transform_feature_pipeline(training, testing):
    """Fit scaling on train rows and transform later rows."""
    import math
    if not training or not testing:
        raise ValueError("training and testing must be non-empty")
    required = {"sales", "debt", "equity", "market_cap", "roe"}
    if any(not isinstance(row, dict) or set(row) != required for row in training + testing):
        raise ValueError("feature records are malformed")
    roe = [float(row["roe"]) for row in training]
    mean = sum(roe) / len(roe)
    std = math.sqrt(sum((value - mean) ** 2 for value in roe) / len(roe))
    if std == 0:
        raise ValueError("training roe must vary")
    def convert(row):
        equity = float(row["equity"])
        market_cap = float(row["market_cap"])
        if equity == 0 or market_cap == 0:
            raise ValueError("ratio denominators cannot be zero")
        return {"debt_equity": float(row["debt"]) / equity, "sales_to_market_cap": float(row["sales"]) / market_cap, "roe_z": (float(row["roe"]) - mean) / std}
    return {"mean": mean, "std": std, "train": [convert(row) for row in training], "test": [convert(row) for row in testing]}
