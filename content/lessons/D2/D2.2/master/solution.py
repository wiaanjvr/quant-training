def sector_confounding_evaluation(rows, material_change):
    """Test the sector omission on a later quarter."""
    import numpy as np
    if not rows or material_change < 0:
        raise ValueError("rows and material threshold are invalid")
    if any(set(row) != {"split", "debt", "sector", "margin"} or row["split"] not in {"train", "test"} for row in rows):
        raise ValueError("records need train/test split, debt, sector and margin")
    train = [row for row in rows if row["split"] == "train"]
    test = [row for row in rows if row["split"] == "test"]
    if len(train) < 3 or not test or set(row["sector"] for row in train) != {"Industrial", "Utility"}:
        raise ValueError("train must include both sectors and test must be non-empty")
    def matrices(part):
        debt = np.asarray([float(row["debt"]) for row in part])
        utility = np.asarray([1.0 if row["sector"] == "Utility" else 0.0 for row in part])
        margin = np.asarray([float(row["margin"]) for row in part])
        return np.column_stack([np.ones(len(part)), debt]), np.column_stack([np.ones(len(part)), debt, utility]), margin
    crude_train, adjusted_train, train_y = matrices(train)
    crude_test, adjusted_test, test_y = matrices(test)
    crude_coef = np.linalg.lstsq(crude_train, train_y, rcond=None)[0]
    adjusted_coef = np.linalg.lstsq(adjusted_train, train_y, rcond=None)[0]
    crude_rmse = float(np.sqrt(np.mean((test_y - crude_test @ crude_coef) ** 2)))
    adjusted_rmse = float(np.sqrt(np.mean((test_y - adjusted_test @ adjusted_coef) ** 2)))
    coefficient_change = abs(float(crude_coef[1]) - float(adjusted_coef[1]))
    improvement = crude_rmse - adjusted_rmse
    if coefficient_change >= material_change and improvement > 0:
        finding = "composition_confounding"
    elif improvement > 0:
        finding = "predictive_only"
    else:
        finding = "no_material_change"
    return {"crude": {"intercept": round(float(crude_coef[0]), 12), "debt": round(float(crude_coef[1]), 12)}, "adjusted": {"intercept": round(float(adjusted_coef[0]), 12), "debt": round(float(adjusted_coef[1]), 12), "utility_shift": round(float(adjusted_coef[2]), 12)}, "test_rmse": {"crude": round(crude_rmse, 12), "adjusted": round(adjusted_rmse, 12)}, "rmse_improvement": round(improvement, 12), "support": {"train_rows": len(train), "test_rows": len(test)}, "finding": finding}
