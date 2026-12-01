# The Goldfarb sleeve: covariance, mandate_portfolio, kkt_multipliers, then SLEEVE, CAPPED_VOL, UNCAPPED_VOL, AT_CAP,
# CAP_PRICE and CAP_PRICE_CHECK, to Naledi's specification.
import numpy as np
import pandas as pd
from scipy.optimize import minimize

TICKERS = ["ALD", "ARDM", "BMH", "BSA", "CGP", "ELB", "FEL", "KMP", "KSC", "LDR", "MMU", "NGB", "OKG", "QLN", "TMH", "WRH"]
CAP = 0.10
