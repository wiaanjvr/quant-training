import numpy as np

from qcheck import check, expect


@check("Cholesky refused Ingrid's matrix")
def e1(s):
    error = s.error or {}
    expect.true(error.get("type") == "LinAlgError" and "cholesky" in s.source,
                "Call `np.linalg.cholesky(C)` on Ingrid's matrix and let it fail.")


@check("Every pair measured on the same days")
def e2(s):
    C_common = np.asarray(s.var("C_common"), dtype=float)
    history = s.var("history")
    expected = history.dropna().corr().to_numpy()
    expect.true(C_common.shape == expected.shape and np.allclose(C_common, expected),
                "`C_common` should be `history.dropna().corr().to_numpy()`.")


@check("Simulated returns from the Cholesky factor")
def e3(s):
    sim = np.asarray(s.var("sim"), dtype=float)
    C_common = np.asarray(s.var("C_common"), dtype=float)
    expect.true(sim.ndim == 2 and sim.shape[1] == C_common.shape[0] and sim.shape[0] >= 1000,
                "`sim` should be `Z @ L.T` with `Z = rng.standard_normal((20_000, 5))`.")
    expect.true(np.abs(np.corrcoef(sim, rowvar=False) - C_common).max() < 0.1,
                "The simulated correlations should match `C_common`: use `Z @ L.T`, not `Z @ L`.")


@check("Ingrid's matrix repaired by clipping")
def e4(s):
    repaired = np.asarray(s.var("repaired"), dtype=float)
    expect.true(repaired.shape == (5, 5) and np.allclose(np.diag(repaired), 1.0) and np.linalg.eigvalsh(repaired).min() > 0,
                "`repaired` should be the clipped matrix rescaled to a unit diagonal: `B / np.outer(d, d)`.")
