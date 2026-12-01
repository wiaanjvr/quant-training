# Assessment: the price of five per cent.
# Write fund_covariance, efficient_portfolio, kkt_report and frontier_slope, then ABIODUN, ABIODUN_VOL, RETURN_PRICE,
# VOL_PER_POINT and CAUTIOUS, to Camille's specification.
import numpy as np
import pandas as pd
from scipy.optimize import minimize

FUNDS = ["MWEI", "SGBE", "KGLD"]
MU = np.array([0.07, 0.04, 0.045])     # research's expected returns, decimals a year
