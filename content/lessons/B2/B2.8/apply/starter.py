# Which optimal portfolio to believe: utility, utility_gradient, shape, run_verdict, lowest_variance_direction,
# best_portfolio, then NALEDI_SHAPE, NALEDI_VERDICTS, IMPOSSIBLE, RESEARCH_BEST and SCIPY_BEST, to Naledi's
# specification. Order of assets: global equities, government bonds, gold, listed property.
import numpy as np
from scipy.optimize import minimize

VOL = np.array([0.16, 0.06, 0.15, 0.19])              # research's volatilities, a year
M = np.array([0.045, 0.006, 0.012, 0.04])            # research's expected returns over cash, a year
RISK_AVERSION = 3.0

RESEARCH_CORRELATION = np.array([[1.0, 0.2, 0.0, 0.6],
                                 [0.2, 1.0, 0.1, 0.2],
                                 [0.0, 0.1, 1.0, 0.05],
                                 [0.6, 0.2, 0.05, 1.0]])
NALEDI_CORRELATION = np.array([[1.0, 0.2, 0.0, 0.9],     # equities and property: the 2025 sell-off
                               [0.2, 1.0, 0.1, -0.3],    # bonds and property: the property trust's factsheets
                               [0.0, 0.1, 1.0, 0.05],
                               [0.9, -0.3, 0.05, 1.0]])

RUN_A = np.array([-0.414371, 1.546725, 0.063506, 0.827419])
RUN_B = np.array([-0.968193, 2.224727, 0.007148, 1.307438])
