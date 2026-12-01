# Explore: Ingrid's stress matrix. Nothing here is graded.
import numpy as np
import pandas as pd

history = pd.read_csv("stress_history.csv", index_col="date")    # daily returns; gaps where her sheet has none
print(history.notna().sum().to_dict())                            # returns per fund

C = history.corr().to_numpy()            # pandas skips missing values pair by pair, as her spreadsheet does
print("eigenvalues:", np.linalg.eigvalsh(C).round(4))

stress_vols = np.array([0.28, 0.28, 0.30, 0.07, 0.20])   # MWEI, MWEF, HAEF, SGBE, KGLD, a year
flagship = np.array([0.40, 0.00, 0.15, 0.35, 0.10])
whitlock = np.array([0.00, 0.40, 0.15, 0.40, 0.05])
active = whitlock - flagship
te_variance = active @ (C * np.outer(stress_vols, stress_vols)) @ active
print("Whitlock tracking variance:", te_variance)

rng = np.random.default_rng(20261201)
