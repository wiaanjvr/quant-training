import math

from qcheck import check, expect


def ref(a, sa, b, sb, rho):
    # Var(aX + bY) written via the covariance, Cov = rho * sa * sb
    cov = rho * sa * sb
    return math.sqrt((a * sa) ** 2 + (b * sb) ** 2 + 2 * a * b * cov)


@check("The Haddads' combined daily currency risk", concept="prob.sum_variance",
       feedback="The day's gain is aX + bY. Its variance is a^2 Var X + b^2 Var Y + 2ab Cov(X, Y); take the square root "
       "at the end, not of each term.")
def haddad(s):
    expect.close(s.call("combined_sd", 3_000_000, 0.0051, 2_000_000, 0.0046, 0.72), ref(3_000_000, 0.0051, 2_000_000, 0.0046, 0.72),
                 kind="closed_form", what="combined_sd(3_000_000, 0.0051, 2_000_000, 0.0046, 0.72)")


@check("Correlations of 1, 0 and -1", category="edge", concept="prob.covariance",
       feedback="Cov(X, Y) = rho sd_X sd_Y. At rho = 1 the risks add like the standard deviations themselves; at 0 the "
       "variances add; at -1 they offset, leaving the difference of the two.")
def extremes(s):
    expect.close(s.call("combined_sd", 1_000_000, 0.01, 2_000_000, 0.005, 1.0), 20_000.0, kind="closed_form", what="combined_sd(1_000_000, 0.01, 2_000_000, 0.005, 1.0)")
    expect.close(s.call("combined_sd", 3, 0.04, 4, 0.03, 0.0), 0.12 * math.sqrt(2), kind="closed_form", what="combined_sd(3, 0.04, 4, 0.03, 0.0)")
    expect.close(s.call("combined_sd", 1_000_000, 0.01, 1_000_000, 0.004, -1.0), 6_000.0, kind="closed_form", what="combined_sd(1_000_000, 0.01, 1_000_000, 0.004, -1.0)")


@check("The benefit of holding the two together", concept="prob.sum_variance",
       feedback="Subtract the combined standard deviation from the sum of the two separate ones, a sd_a + b sd_b. It is 0 "
       "when the correlation is 1 and grows as the correlation falls.")
def benefit(s):
    for rho in (0.72, 1.0, 0.0):
        want = 3_000_000 * 0.0051 + 2_000_000 * 0.0046 - ref(3_000_000, 0.0051, 2_000_000, 0.0046, rho)
        expect.close(s.call("diversification_benefit", 3_000_000, 0.0051, 2_000_000, 0.0046, rho), want, tol=1e-6,
                     what=f"diversification_benefit(3_000_000, 0.0051, 2_000_000, 0.0046, {rho})")
