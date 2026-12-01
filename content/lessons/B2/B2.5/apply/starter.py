# Which fund adds the most risk? fund_returns, portfolio_volatility, volatility_gradient, directional_change,
# riskiest_increase, and at least two test_ functions, to Naledi's specification.
import numpy as np
import pandas as pd

FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
WEIGHTS = np.array([0.40, 0.15, 0.35, 0.10])
