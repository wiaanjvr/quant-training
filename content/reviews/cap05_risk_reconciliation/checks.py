import math

import numpy as np
import pandas as pd

from qcheck import check, expect

EXPOSURES = pd.DataFrame(
    {"equity": [1_000_000.0, -150_000.0, 0.0], "rates": [100_000.0, -450_000.0, 80_000.0]},
    index=["growth", "hedge", "defensive"],
)
COVARIANCE = pd.DataFrame(
    [[0.0004, 0.00005], [0.00005, 0.000009]],
    index=["equity", "rates"], columns=["equity", "rates"],
)


@check("Signed components reconcile to volatility", concept="risk.risk_decomposition",
       feedback="Multiply each sleeve loading by the covariance x total-loading vector and divide by portfolio volatility. "
       "Then check both component and share totals.")
def exact(s):
    got = s.call("euler_components", EXPOSURES, COVARIANCE)
    total = EXPOSURES.sum()
    sigma = math.sqrt(float(total @ COVARIANCE @ total))
    want = EXPOSURES.to_numpy() @ (COVARIANCE.to_numpy() @ total.to_numpy()) / sigma
    expect.seq_close(got["component"], want, tol=1e-9, what="Euler components")
    expect.close(float(got["component"].sum()), sigma, rel=1e-12, what="component sum")
    expect.close(float(got["share"].sum()), 1.0, rel=1e-12, what="share sum")
    expect.true(float(got.at["hedge", "component"]) < 0, "A hedging sleeve's negative component disappeared.")


@check("Factor order comes from the covariance labels, not column position", category="edge",
       concept="risk.marginal_contribution", feedback="Reindex both the sleeve columns and the common factor vector by the "
       "covariance's labels. Do not assume incoming DataFrames were in the same order.")
def labels(s):
    got = s.call("euler_components", EXPOSURES[["rates", "equity"]], COVARIANCE)
    want = s.call("euler_components", EXPOSURES, COVARIANCE)
    expect.seq_close(got["component"], want["component"], tol=1e-8, what="reordered factor components")


@check("Nothing given to the function changes", category="quality", concept="risk.risk_decomposition",
       feedback="Copy or reindex the inputs without assigning into them. Both labelled DataFrames must return unchanged.")
def no_mutation(s):
    s.expect_no_mutation("euler_components", EXPOSURES, COVARIANCE)


@check("Invalid or zero-variance books are rejected", category="edge", concept="risk.risk_decomposition",
       feedback="A decomposition needs matching factors and positive portfolio variance. These are model errors, not zeros.")
def invalid(s):
    expect.raises(ValueError, s.fn("euler_components"),
                  EXPOSURES.rename(columns={"rates": "credit"}), COVARIANCE)
    expect.raises(ValueError, s.fn("euler_components"), EXPOSURES * 0, COVARIANCE)


@check("Hidden check", hidden=True, category="edge", concept="risk.marginal_contribution",
       feedback="A hidden two-sleeve book can carry a negative portfolio return exposure and cross-covariance. The Euler "
       "row formula still reconciles exactly; do not use standalone variances.")
def hidden(s):
    x = pd.DataFrame([[10.0, -4.0], [-7.0, 2.0]], index=["long", "offset"], columns=["a", "b"])
    c = pd.DataFrame([[1.0, 0.4], [0.4, 0.5]], index=["a", "b"], columns=["a", "b"])
    got = s.call("euler_components", x, c)
    total = x.sum()
    sigma = math.sqrt(float(total @ c @ total))
    expect.close(float(got["component"].sum()), sigma, rel=1e-12, what="hidden reconciled components")
