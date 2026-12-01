# Which optimal portfolio to believe: utility, utility_gradient, shape, run_verdict, lowest_variance_direction,
# best_portfolio, then NALEDI_SHAPE, NALEDI_VERDICTS, IMPOSSIBLE, RESEARCH_BEST and SCIPY_BEST, to Naledi's
# specification. Order of assets: global equities, government bonds, gold, listed property.
import numpy as np
from scipy.optimize import minimize

VOL = np.array([0.16, 0.06, 0.15, 0.19])              # research's volatilities, a year
M = np.array([0.045, 0.006, 0.012, 0.04])            # research's expected returns over cash, a year
RISK_AVERSION = 3.0

RESEARCH_CORRELATION = np.array([[1.0, 0.2, 0.0, 0.6],
                                 [0.2, 1.0, 0.1, 0.2],
                                 [0.0, 0.1, 1.0, 0.05],
                                 [0.6, 0.2, 0.05, 1.0]])
NALEDI_CORRELATION = np.array([[1.0, 0.2, 0.0, 0.9],     # equities and property: the 2025 sell-off
                               [0.2, 1.0, 0.1, -0.3],    # bonds and property: the property trust's factsheets
                               [0.0, 0.1, 1.0, 0.05],
                               [0.9, -0.3, 0.05, 1.0]])

RUN_A = np.array([-0.414371, 1.546725, 0.063506, 0.827419])
RUN_B = np.array([-0.968193, 2.224727, 0.007148, 1.307438])


def utility(w, m, cov, risk_aversion):
    """U = w'm - (lambda / 2) w' cov w."""
    return float(w @ m - risk_aversion / 2 * w @ cov @ w)


def utility_gradient(w, m, cov, risk_aversion):
    """m - lambda cov w. The Hessian is -lambda cov, so cov alone decides whether U is concave."""
    return m - risk_aversion * cov @ w


def shape(cov, tol=1e-10):
    """'strictly concave', 'concave' or 'not concave', from the eigenvalues of cov."""
    smallest = np.linalg.eigvalsh(cov)[0]
    if smallest > tol:
        return "strictly concave"
    if smallest >= -tol:
        return "concave"
    return "not concave"


def run_verdict(w, m, cov, risk_aversion, tol=1e-6):
    """A stationary point of a concave U is a global maximum; of a U that is not concave, it is a saddle."""
    if np.linalg.norm(utility_gradient(w, m, cov, risk_aversion)) > tol:
        return "not stationary"
    return "saddle" if shape(cov) == "not concave" else "optimal"


def lowest_variance_direction(cov):
    """The unit vector d minimising d' cov d: the eigenvector of the smallest eigenvalue, which is that variance."""
    values, vectors = np.linalg.eigh(cov)
    return vectors[:, 0], float(values[0])


def best_portfolio(m, cov, risk_aversion):
    """The unique maximiser, cov w = m / lambda, when U is strictly concave."""
    if shape(cov) != "strictly concave":
        raise ValueError("U has no unique maximum with this covariance matrix")
    return np.linalg.solve(cov, m / risk_aversion)


research_cov = np.outer(VOL, VOL) * RESEARCH_CORRELATION
naledi_cov = np.outer(VOL, VOL) * NALEDI_CORRELATION

NALEDI_SHAPE = shape(naledi_cov)
NALEDI_VERDICTS = [run_verdict(run, M, naledi_cov, RISK_AVERSION) for run in (RUN_A, RUN_B)]
IMPOSSIBLE = lowest_variance_direction(naledi_cov)[1]
RESEARCH_BEST = best_portfolio(M, research_cov, RISK_AVERSION)
SCIPY_BEST = minimize(lambda w: -utility(w, M, research_cov, RISK_AVERSION), RUN_A,
                      jac=lambda w: -utility_gradient(w, M, research_cov, RISK_AVERSION)).x

print(NALEDI_SHAPE, NALEDI_VERDICTS, f"impossible variance {IMPOSSIBLE:.6f}")
print("U(RUN_A) =", round(utility(RUN_A, M, naledi_cov, RISK_AVERSION), 5), "U(RUN_B) =", round(utility(RUN_B, M, naledi_cov, RISK_AVERSION), 5))
print("Research's best:", RESEARCH_BEST.round(4), "cash", round(1 - RESEARCH_BEST.sum(), 4), "| scipy:", SCIPY_BEST.round(4))
