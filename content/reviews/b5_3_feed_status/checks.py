import numpy as np

from qcheck import check, expect, short

P = np.array([[0.94, 0.05, 0.01], [0.50, 0.40, 0.10], [0.30, 0.20, 0.50]])


def reference(M):
    values, vectors = np.linalg.eig(M.T)
    v = np.real(vectors[:, np.argmin(np.abs(values - 1))])
    return v / v.sum()


def outlook(s, M, label):
    got = s.call("feed_outlook", M)
    expect.true(isinstance(got, dict) and {"long_run", "outage_days"} <= set(got),
                f"`feed_outlook({label})` should return a dict with \"long_run\" and \"outage_days\", but it returned {short(got)}.")
    return got


@check("Dev's feed", concept="stat.stationary_distribution",
       feedback="The long-run shares solve pi P = pi with the entries summing to one: a left eigenvector of P for the "
       "eigenvalue 1, scaled to sum to one.")
def feed(s):
    got = outlook(s, P.copy(), "P")
    expect.seq_close(list(np.ravel(got["long_run"])), list(reference(P)), tol=1e-9, what='feed_outlook(P)["long_run"]')


@check("Outage length", concept="stat.markov_chains",
       feedback="An outage continues each morning with probability P[2, 2], so its length is geometric with mean "
       "1 / (1 - P[2, 2]).")
def outage(s):
    got = outlook(s, P.copy(), "P")
    expect.close(got["outage_days"], 2.0, kind="closed_form", what='feed_outlook(P)["outage_days"]')


@check("A worse quarter", category="edge", concept="stat.stationary_distribution",
       feedback="Use the matrix you are given: the same method gives the long-run shares of any chain.")
def worse(s):
    M = np.array([[0.80, 0.15, 0.05], [0.40, 0.40, 0.20], [0.20, 0.20, 0.60]])
    got = outlook(s, M.copy(), "a worse quarter")
    expect.seq_close(list(np.ravel(got["long_run"])), list(reference(M)), tol=1e-9, what='feed_outlook(worse)["long_run"]')
    expect.close(got["outage_days"], 2.5, kind="closed_form", what='feed_outlook(worse)["outage_days"]')
