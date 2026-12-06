def compare_omitted_sector_models(rows):
    """Compare debt-only and sector-adjusted fits."""
    import numpy as np
    if not isinstance(rows, list) or len(rows) < 3:
        raise ValueError("at least three rows are required")
    if any(set(row) != {"debt", "sector", "margin"} for row in rows):
        raise ValueError("row fields are malformed")
    debt = np.asarray([float(row["debt"]) for row in rows])
    utility = np.asarray([1.0 if row["sector"] == "Utility" else 0.0 for row in rows])
    if not {"Industrial", "Utility"} == set(row["sector"] for row in rows):
        raise ValueError("this comparison needs Industrial and Utility rows")
    margin = np.asarray([float(row["margin"]) for row in rows])
    crude_matrix = np.column_stack([np.ones(len(rows)), debt])
    adjusted_matrix = np.column_stack([np.ones(len(rows)), debt, utility])
    crude = np.linalg.lstsq(crude_matrix, margin, rcond=None)[0]
    adjusted = np.linalg.lstsq(adjusted_matrix, margin, rcond=None)[0]
    crude_rmse = float(np.sqrt(np.mean((margin - crude_matrix @ crude) ** 2)))
    adjusted_rmse = float(np.sqrt(np.mean((margin - adjusted_matrix @ adjusted) ** 2)))
    return {"crude_debt": round(float(crude[1]), 12), "adjusted_debt": round(float(adjusted[1]), 12), "utility_shift": round(float(adjusted[2]), 12), "crude_rmse": crude_rmse, "adjusted_rmse": adjusted_rmse, "coefficient_change": round(float(crude[1] - adjusted[1]), 12)}
