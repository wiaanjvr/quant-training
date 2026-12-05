import numpy as np

from qcheck import check, expect, short

P = np.array([[0.80, 0.12, 0.05, 0.03], [0.10, 0.75, 0.10, 0.05], [0.02, 0.08, 0.78, 0.12], [0, 0, 0, 1.0]])


def reference(M):
    """Expected times solve m = 1 + Q m."""
    Q = M[:3, :3]
    return np.linalg.solve(np.eye(3) - Q, np.ones(3))


@check("Camille's households", concept="stat.absorbing_states",
       feedback="Drop the departed row and column to get Q; N = (I - Q)^-1, and its row sums are the expected years "
       "until departure.")
def households(s):
    got = np.ravel(np.asarray(s.call("years_with_us", P.copy()), dtype=float))
    expect.seq_close(list(got), list(reference(P)), tol=1e-9, what="years_with_us(P)")


@check("Every year counts, not just the first spell", category="edge", concept="stat.absorbing_states",
       feedback="1 / (1 - p_ii) is only the first spell in a state. A client moves between states before leaving, and the "
       "fundamental matrix adds up all of those years.")
def not_spell(s):
    got = np.ravel(np.asarray(s.call("years_with_us", P.copy()), dtype=float))
    expect.true(abs(got[0] - 5.0) > 1, "A growing client's first spell lasts 5 years on average, but they stay far longer.")


@check("A harder year", category="edge", concept="stat.absorbing_states",
       feedback="Use the matrix you are given.")
def harder(s):
    M = np.array([[0.70, 0.15, 0.08, 0.07], [0.10, 0.65, 0.15, 0.10], [0.02, 0.08, 0.70, 0.20], [0, 0, 0, 1.0]])
    got = np.ravel(np.asarray(s.call("years_with_us", M.copy()), dtype=float))
    expect.seq_close(list(got), list(reference(M)), tol=1e-9, what="years_with_us(harder)")
