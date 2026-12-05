import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

NAMES = ["Global equity fund", "UK equity fund", "Gilt fund", "Property trust"]
VOLS = np.array([0.16, 0.14, 0.07, 0.22])
CORR = np.array([[1.0, 0.8, -0.2, 0.5], [0.8, 1.0, -0.1, 0.6], [-0.2, -0.1, 1.0, 0.1], [0.5, 0.6, 0.1, 1.0]])
COV = pd.DataFrame(CORR * np.outer(VOLS, VOLS), index=NAMES, columns=NAMES)
VALUES = pd.Series({"Gilt fund": 900_000, "Global equity fund": 1_400_000, "Property trust": 300_000, "UK equity fund": 600_000})


def reference(values, cov):
    v = values.to_numpy(float)
    S = np.array([[cov.at[a, b] for b in values.index] for a in values.index])
    sigma = math.sqrt(v @ S @ v)
    return S @ v / sigma, sigma


@check("Components in pounds add up to the risk", concept="risk.risk_decomposition",
       feedback="sigma = sqrt(v' S v) with S aligned to the values by name; marginal = (S v) / sigma; component = value x "
       "marginal. The components must add up to sigma.")
def components(s):
    got = s.call("risk_in_pounds", VALUES, COV)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(VALUES.index),
                f"`risk_in_pounds(values, cov)` should be a DataFrame indexed like values; it is {short(got)}.")
    marginal, sigma = reference(VALUES, COV)
    for i, name in enumerate(VALUES.index):
        expect.close(float(got.loc[name, "marginal"]), marginal[i], rel=1e-9, what=f"risk_in_pounds(...).loc[{name!r}, 'marginal']")
        expect.close(float(got.loc[name, "component"]), VALUES[name] * marginal[i], rel=1e-9, what=f"risk_in_pounds(...).loc[{name!r}, 'component']")
    expect.close(float(got["component"].sum()), sigma, rel=1e-9, what="risk_in_pounds(...)['component'].sum()")


@check("The first to trim", concept="risk.marginal_contribution",
       feedback="Selling a pound of a holding changes sigma by minus its marginal contribution: trim the highest marginal, "
       "not the largest component.")
def first(s):
    marginal, _ = reference(VALUES, COV)
    expect.equal(s.call("trim_first", VALUES, COV), VALUES.index[int(np.argmax(marginal))], what="trim_first(values, cov)")


@check("Another family, a covariance with more names", category="edge", concept="risk.marginal_contribution",
       feedback="Use only the names the family holds, matched by label: the covariance may list more holdings, in another "
       "order.")
def other(s):
    values = pd.Series({"UK equity fund": 2_000_000, "Gilt fund": 500_000})
    marginal, sigma = reference(values, COV)
    got = s.call("risk_in_pounds", values, COV.iloc[::-1, ::-1])
    expect.close(float(got["component"].sum()), sigma, rel=1e-9, what="risk_in_pounds(two holdings, a larger cov)['component'].sum()")
    expect.equal(s.call("trim_first", values, COV.iloc[::-1, ::-1]), values.index[int(np.argmax(marginal))], what="trim_first(two holdings, ...)")
