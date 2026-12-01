# Ingrid's stress matrix: stitched_correlation, common_window_correlation, validate_correlation,
# repair_correlation, and at least two test_ functions for the repair.
import numpy as np
import pandas as pd

history = pd.read_csv("stress_history.csv", index_col="date")
stress_vols = np.array([0.28, 0.28, 0.30, 0.07, 0.20])       # MWEI, MWEF, HAEF, SGBE, KGLD: a year, as decimals
active = np.array([-0.40, 0.40, 0.00, 0.05, -0.05])           # the Whitlock trust minus the flagship
