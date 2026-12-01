import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect

BROKER = {
    "ALD": 17.2, "ARDM": 21.4, "ASE": 12.9, "BKL": 9.8, "CGP": 14.6, "CRA": 23.1, "DVR": 19.5,
    "ELB": 640.0, "FEL": 11.3, "GWC": np.nan, "HLD": 27.8, "HXR": 455.0, "KMP": 15.9, "LDR": 31.2,
    "MDO": 13.4, "QLN": 24.6, "SLH": 8.7, "THB": 18.1, "VRC": 22.5, "WRW": 16.4,
}


def reference(values, lower, upper):
    v = np.asarray(values, dtype=float)
    low, high = np.nanquantile(v, lower), np.nanquantile(v, upper)
    return float(np.nanmean(np.clip(v, low, high)))


def mean_of(s, values, what, *args):
    result = s.call("winsorised_mean", values, *args)
    try:
        return float(result)
    except (TypeError, ValueError):
        raise CheckFailed(f"`{what}` should return a single number, but it returned {type(result).__name__}.") from None


@check(
    "The broker's group: a typical P/E in the twenties, not 74",
    concept="ds.winsorisation",
    feedback="Take `values.quantile(0.10)` and `values.quantile(0.90)`, clip the Series to them, and average. "
    "Winsorising keeps ELB and HXR in the average, pulled in to the edge of the group; deleting them would be "
    "a different calculation.",
)
def broker_group(s):
    pe = pd.Series(BROKER)
    expect.close(mean_of(s, pe, "winsorised_mean(forward_pe)"), reference(pe, 0.10, 0.90), tol=1e-9, what="winsorised_mean(forward_pe)")


@check(
    "Other quantiles, and none at all",
    category="edge",
    concept="ds.robust_summaries",
    feedback="`lower` and `upper` are parameters: use the values passed in. With 0 and 1 the quantiles are the "
    "smallest and largest values, nothing is clipped, and the result is the ordinary mean.",
)
def other_quantiles(s):
    pe = pd.Series(BROKER)
    expect.close(mean_of(s, pe, "winsorised_mean(forward_pe, 0.05, 0.95)", 0.05, 0.95), reference(pe, 0.05, 0.95), tol=1e-9, what="winsorised_mean(forward_pe, 0.05, 0.95)")
    expect.close(mean_of(s, pe, "winsorised_mean(forward_pe, 0.0, 1.0)", 0.0, 1.0), float(pe.mean()), tol=1e-9, what="winsorised_mean(forward_pe, 0.0, 1.0)")


@check(
    "Missing estimates are ignored, not counted as zero",
    category="edge",
    concept="ds.winsorisation",
    feedback="A company with no estimate has no P/E, not a P/E of zero. `quantile`, `clip` and `mean` all leave "
    "missing values out; filling them with 0 first drags the lower edge and the average down.",
)
def missing_estimates(s):
    pe = pd.Series({"ALD": 12.0, "CRA": np.nan, "HLD": 30.0, "KMP": 15.0, "LDR": np.nan, "QLN": 18.0, "SLH": 900.0, "THB": 21.0})
    expect.close(mean_of(s, pe, "winsorised_mean(estimates, 0.2, 0.8)", 0.2, 0.8), reference(pe, 0.2, 0.8), tol=1e-9, what="winsorised_mean(estimates, 0.2, 0.8)")


@check(
    "The Series given is not changed",
    category="quality",
    concept="ds.winsorisation",
    feedback="The broker's figures are the record of what the broker said. `clip` returns a new Series; "
    "assigning into `values` changes the caller's.",
)
def untouched(s):
    pe = pd.Series(BROKER)
    before = pe.copy()
    try:
        s.fn("winsorised_mean")(pe)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`winsorised_mean(forward_pe)` raised {type(exc).__name__}: {exc}") from None
    expect.true(pe.equals(before), "`winsorised_mean` changed the Series it was given.")
