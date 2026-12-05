import numpy as np
import pandas as pd
from scipy.optimize import minimize

from qcheck import check, expect


COV = pd.DataFrame(
    [[0.040, 0.008, 0.003], [0.008, 0.090, 0.010], [0.003, 0.010, 0.160]],
    index=["A", "B", "C"],
    columns=["A", "B", "C"],
)


@check("A capped portfolio with its KKT weights", concept="calc.kkt",
       feedback="Minimise variance over the budget and both bounds. A position at the cap can have a different marginal "
       "variance, and the multipliers must have the correct sign.")
def weights(s):
    got = s.call("capped_min_variance", COV, 0.50)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(COV.index), "Return a Series in covariance-label order.")
    x = got.to_numpy(float)
    expect.true(x.min() >= -1e-9 and x.max() <= 0.50 + 1e-9 and abs(x.sum() - 1) < 1e-8, "The returned weights break a rule.")
    ref = minimize(lambda w: w @ COV.to_numpy() @ w, [0.5, 0.3, 0.2], method="SLSQP",
                   bounds=[(0, 0.5)] * 3, constraints={"type": "eq", "fun": lambda w: w.sum() - 1},
                   options={"ftol": 1e-13}).x
    expect.close(x @ COV.to_numpy() @ x, ref @ COV.to_numpy() @ ref, rel=1e-8, what="minimum portfolio variance")


@check("An uncapped call uses no artificial equal-weight rule", concept="opt.mandate_constraints",
       feedback="The common cap is an upper bound, not a reason to force equal weights.")
def open_cap(s):
    got = s.call("capped_min_variance", COV, 1.0).to_numpy(float)
    expect.true(float(np.max(got)) < 0.75, "The unconstrained optimum is not a 60/20/20 placeholder.")


@check("An impossible common cap", hidden=True, concept="opt.mandate_constraints",
       feedback="The weights need to sum to one; n assets each below 1/n leave no budget for a feasible portfolio.")
def impossible(s):
    err = expect.raises(ValueError, s.fn("capped_min_variance"), COV, 0.30, what="capped_min_variance(..., cap=0.30)")
    expect.true(str(err).lower().startswith("infeasible"), "The error should begin 'infeasible'.")
