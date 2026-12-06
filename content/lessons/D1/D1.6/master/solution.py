def build_point_in_time_features(training, future_rows, decision_date):
    """Construct a deployable, point-in-time feature table."""
    import math
    required = {"company", "available_on", "sales", "debt", "equity", "market_cap", "roe"}
    if not training or not isinstance(future_rows, list):
        raise ValueError("training is required and future rows must be a list")
    if any(not isinstance(row, dict) or set(row) != required for row in training):
        raise ValueError("training row is malformed")
    roe = [float(row["roe"]) for row in training]
    mean = sum(roe) / len(roe)
    std = math.sqrt(sum((value - mean) ** 2 for value in roe) / len(roe))
    if std == 0:
        raise ValueError("training ROE must vary")
    features = []
    rejected = []
    for row in future_rows:
        if not isinstance(row, dict) or set(row) != required:
            rejected.append("<malformed>")
            continue
        try:
            equity = float(row["equity"])
            market_cap = float(row["market_cap"])
            if str(row["available_on"]) > str(decision_date) or equity == 0 or market_cap == 0:
                raise ValueError
            features.append({"company": row["company"], "debt_equity": float(row["debt"]) / equity, "sales_to_market_cap": float(row["sales"]) / market_cap, "roe_z": (float(row["roe"]) - mean) / std})
        except (TypeError, ValueError):
            rejected.append(row["company"])
    return {"decision_date": decision_date, "scaler": {"mean": mean, "std": std}, "features": features, "rejected": rejected}
