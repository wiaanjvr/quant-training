import numpy as np
import pandas as pd


def winsorised_mean(values, lower=0.10, upper=0.90):
    """Mean of `values` after pulling values beyond the `lower` and `upper` quantiles in to them."""
    clipped = values.clip(lower=values.quantile(lower), upper=values.quantile(upper))
    return float(clipped.mean())


# The broker's forward P/E estimates. ELB and HXR expect almost no earnings next year; GWC has no estimate.
forward_pe = pd.Series(
    {
        "ALD": 17.2, "ARDM": 21.4, "ASE": 12.9, "BKL": 9.8, "CGP": 14.6, "CRA": 23.1, "DVR": 19.5,
        "ELB": 640.0, "FEL": 11.3, "GWC": np.nan, "HLD": 27.8, "HXR": 455.0, "KMP": 15.9, "LDR": 31.2,
        "MDO": 13.4, "QLN": 24.6, "SLH": 8.7, "THB": 18.1, "VRC": 22.5, "WRW": 16.4,
    }
)
print("plain mean:", round(forward_pe.mean(), 1))
print("winsorised mean:", winsorised_mean(forward_pe))
