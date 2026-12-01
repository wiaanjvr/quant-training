# Part 1: the model. Write portfolio_moments, draw_returns and simulate_paths to the briefing's rules, and at least
# three test_ functions that pin simulate_paths down on cases you can work out by hand.
import math

import numpy as np

MODEL = {"w_equity": 0.6, "mu_e": 0.07, "sd_e": 0.17, "mu_b": 0.035, "sd_b": 0.06, "rho": 0.2, "df": None}
