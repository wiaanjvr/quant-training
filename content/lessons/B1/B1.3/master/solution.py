# Assessment: Naledi's shortlist.
import numpy as np
import pandas as pd


def solve_mix(A, b):
    """The weights w with A w = b, solved without inverting; ValueError if A is not square or is singular."""
    A = np.asarray(A, dtype=float)
    if A.ndim != 2 or A.shape[0] != A.shape[1]:
        raise ValueError(f"a mix needs as many funds as asset classes, not shape {A.shape}")
    if np.linalg.cond(A) > 1e12:
        raise ValueError("singular: these funds cannot give a unique mix")
    try:
        return np.linalg.solve(A, b)
    except np.linalg.LinAlgError as error:
        raise ValueError(f"singular: {error}") from error


def rounding_sensitivity(A, b, unit=0.001):
    """The largest change in any weight when one entry of A is increased by unit, every entry in turn."""
    A = np.asarray(A, dtype=float)
    weights = solve_mix(A, b)
    largest = 0.0
    for i in range(A.shape[0]):
        for j in range(A.shape[1]):
            nudged = A.copy()
            nudged[i, j] += unit
            largest = max(largest, float(np.abs(solve_mix(nudged, b) - weights).max()))
    return largest


def assess(A, b):
    """Weights, condition number, rounding sensitivity and a verdict: singular, fragile, short or ok."""
    A = np.asarray(A, dtype=float)
    if A.ndim != 2 or A.shape[0] != A.shape[1]:
        raise ValueError(f"cannot assess a matrix of shape {A.shape}")
    condition = float(np.linalg.cond(A))
    try:
        weights = solve_mix(A, b)
    except ValueError:
        return {"status": "singular", "weights": None, "condition": condition, "sensitivity": None}
    if condition > 100:
        status = "fragile"
    elif (weights < -1e-9).any():
        status = "short"
    else:
        status = "ok"
    return {"status": status, "weights": weights, "condition": condition, "sensitivity": rounding_sensitivity(A, b)}


sheets = pd.read_csv("factsheets.csv").set_index("fund_id")
target = np.array([0.60, 0.30, 0.10])
for trio in (["KCF", "OBA", "FGE"], ["KCF", "OBA", "RBF"], ["KCF", "OBA", "WSB"], ["KCF", "OBA", "OBI"], ["TGF", "WSB", "FGE"]):
    A = sheets.loc[trio, ["equity", "bonds", "cash"]].to_numpy().T
    result = assess(A, target)
    print(trio, result["status"], "condition", round(result["condition"], 1), "sensitivity", result["sensitivity"])
