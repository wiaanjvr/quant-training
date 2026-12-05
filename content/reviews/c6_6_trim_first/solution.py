import numpy as np
import pandas as pd


def risk_in_pounds(values, cov):
    """Marginal and component contributions to the annual standard deviation in pounds."""
    names = list(values.index)
    S = cov.loc[names, names]
    v = values.astype(float)
    sigma = float(np.sqrt(v @ S @ v))
    marginal = S @ v / sigma
    return pd.DataFrame({"marginal": marginal, "component": v * marginal})


def trim_first(values, cov):
    """The holding whose pound adds the most risk."""
    return risk_in_pounds(values, cov)["marginal"].idxmax()
