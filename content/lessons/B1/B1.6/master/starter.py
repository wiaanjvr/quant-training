# Assessment: the crisis pack.
# Write crisis_covariance, simulate_days and worst_day to Ingrid's specification.
import numpy as np

classes = ["global equities", "UK equities", "emerging equities", "government bonds", "corporate bonds", "gold", "listed property"]
crisis_C = np.array([
    [1.00, 0.92, 0.88, -0.50, 0.65, -0.20, 0.85],
    [0.92, 1.00, 0.80, -0.45, 0.60, -0.15, 0.80],
    [0.88, 0.80, 1.00, -0.35, 0.60, -0.10, 0.75],
    [-0.50, -0.45, -0.35, 1.00, 0.45, 0.35, -0.40],
    [0.65, 0.60, 0.60, 0.45, 1.00, 0.10, 0.55],
    [-0.20, -0.15, -0.10, 0.35, 0.10, 1.00, -0.15],
    [0.85, 0.80, 0.75, -0.40, 0.55, -0.15, 1.00],
])
crisis_vols = np.array([0.025, 0.024, 0.030, 0.006, 0.009, 0.015, 0.028])   # daily, as decimals
balanced = np.array([0.30, 0.10, 0.05, 0.25, 0.15, 0.05, 0.10])
