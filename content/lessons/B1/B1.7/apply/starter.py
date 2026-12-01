# Naledi's planning model: exposure_matrix, solve_all, max_residuals and benchmark.
import statistics
import time

import numpy as np
import pandas as pd
import scipy.linalg

exposures = pd.read_csv("fund_exposures.csv")
targets = pd.read_csv("planning_targets.csv")
funds = list(exposures["fund_id"])
buckets = ["uk_equity", "overseas_equity", "government_bonds", "corporate_bonds", "property", "cash"]


def dev_solve_all(A, B):
    """Dev's script: one inverse per portfolio."""
    W = np.zeros((len(B), A.shape[1]))
    for i, b in enumerate(B):
        W[i] = np.linalg.inv(A) @ b
    return W
