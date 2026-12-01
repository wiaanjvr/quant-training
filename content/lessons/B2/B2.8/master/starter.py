# Assessment: where the extra half per cent came from.
# Write log_growth, portfolio_returns, volatility_drag, diversification_return and diversification_estimate, then
# FLAGSHIP_DIVERSIFICATION, FLAGSHIP_ESTIMATE and DRAG, to Eleanor's specification.
import numpy as np
import pandas as pd

FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
WEIGHTS = np.array([0.40, 0.15, 0.35, 0.10])
