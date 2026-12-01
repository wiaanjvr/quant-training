import numpy as np


def face_amounts(cash_flows, needs):
    """Face value of each bond so that the payments meet every year's need exactly."""
    if cash_flows.shape[0] != cash_flows.shape[1]:
        raise ValueError(f"{cash_flows.shape[0]} years cannot be matched exactly with {cash_flows.shape[1]} bonds")
    if np.linalg.cond(cash_flows) > 1e12:
        raise ValueError("singular: these bonds cannot meet the needs in a unique way")
    return np.linalg.solve(cash_flows, needs)


cash_flows = np.array([[1.03, 0.045, 0.06], [0.0, 1.045, 0.06], [0.0, 0.0, 1.06]])
print(face_amounts(cash_flows, np.array([180_000.0, 190_000.0, 200_000.0])).round(2))
