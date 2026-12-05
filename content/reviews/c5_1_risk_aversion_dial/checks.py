import numpy as np

from qcheck import check, expect


def brute(mu, vol, corr, delta):
    """Independent: evaluate U on a fine grid of long-only weights and refine around the best."""
    S = np.array([[vol[0] ** 2, corr * vol[0] * vol[1]], [corr * vol[0] * vol[1], vol[1] ** 2]])
    grid = np.linspace(0, 1, 200001)
    W = np.column_stack([grid, 1 - grid])
    u = W @ np.array(mu) - delta / 2 * np.einsum("ij,jk,ik->i", W, S, W)
    return float(grid[np.argmax(u)])


@check("Dev's example", concept="opt.risk_aversion",
       feedback="Maximise U over the one free weight: dU/dw = (mu1 - mu2) - delta (w (s1^2 + s2^2 - 2 s12) - s2^2 + s12).")
def example(s):
    expect.close(s.call("two_fund_split", (0.07, 0.035), (0.15, 0.05), 0.1, 3.0), brute((0.07, 0.035), (0.15, 0.05), 0.1, 3.0),
                 tol=1e-5, what="two_fund_split((0.07, 0.035), (0.15, 0.05), 0.1, 3.0)")


@check("Other clients", concept="opt.mvo_formulation",
       feedback="The utility has the half: the variance charge is delta / 2 times w' Sigma w. Correlation enters through "
       "the covariance corr x vol1 x vol2.")
def others(s):
    for args in (((0.06, 0.04), (0.12, 0.08), -0.3, 5.0), ((0.09, 0.03), (0.20, 0.06), 0.4, 8.0)):
        expect.close(s.call("two_fund_split", *args), brute(*args), tol=1e-5, what=f"two_fund_split{args}")


@check("Clipped at the bounds", category="edge", concept="opt.mvo_formulation",
       feedback="Without short positions the weight stays in [0, 1]: a stationary point outside that range means the "
       "optimum is at the nearer bound, because U is concave in the weight.")
def bounds(s):
    expect.close(s.call("two_fund_split", (0.10, 0.03), (0.15, 0.05), 0.0, 0.5), 1.0, tol=1e-12,
                 what="two_fund_split((0.10, 0.03), (0.15, 0.05), 0.0, 0.5)")
    expect.close(s.call("two_fund_split", (0.02, 0.05), (0.15, 0.05), 0.0, 2.0), 0.0, tol=1e-12,
                 what="two_fund_split((0.02, 0.05), (0.15, 0.05), 0.0, 2.0)")


@check("A risk aversion that is not positive", category="edge", concept="opt.risk_aversion",
       feedback="delta is a charge per unit of variance; zero or a negative value is not a risk aversion. Raise ValueError.")
def bad_delta(s):
    expect.raises(ValueError, s.fn("two_fund_split"), (0.07, 0.035), (0.15, 0.05), 0.1, 0.0,
                  what="two_fund_split(..., delta=0.0)")
