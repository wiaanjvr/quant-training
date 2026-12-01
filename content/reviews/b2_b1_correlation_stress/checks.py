from scipy.optimize import minimize_scalar

from qcheck import check, expect


def ref_min(sd1, sd2, rho):
    var = lambda w: w**2 * sd1**2 + (1 - w) ** 2 * sd2**2 + 2 * w * (1 - w) * rho * sd1 * sd2
    w = minimize_scalar(var, bounds=(-3, 3), method="bounded", options={"xatol": 1e-12}).x
    return w, var(w)


@check("min_variance_two: the Lagrange split", concept="calc.lagrange_multipliers",
       feedback="Equal marginal variances and a budget of one give w1 = (sd2^2 - c) / (sd1^2 + sd2^2 - 2c) with c = rho sd1 sd2, "
       "and the variance (sd1^2 sd2^2 - c^2) over the same denominator.")
def split(s):
    for args in ((0.15, 0.10, 0.3), (0.2, 0.05, -0.4)):
        got = s.call("min_variance_two", *args)
        w, v = ref_min(*args)
        expect.close(float(got[0]), w, kind="numerical", what=f"min_variance_two{args}[0]")
        expect.close(float(got[1]), v, kind="numerical", what=f"min_variance_two{args}[1]")


@check("The two slopes agree", concept="calc.derivative",
       feedback="Re-solving moves the weights, but at an optimum that changes the variance only to second order. So the "
       "central difference of the re-solved minimum equals the partial derivative at fixed weights, 2 w1 w2 sd1 sd2.")
def slopes(s):
    for args in ((0.15, 0.10, 0.3), (0.2, 0.05, -0.4)):
        w = ref_min(*args)[0]
        want = 2 * w * (1 - w) * args[0] * args[1]
        expect.close(s.call("slope_at_fixed_weights", *args), want, kind="numerical", what=f"slope_at_fixed_weights{args}")
        expect.close(s.call("slope_by_resolving", *args, 1e-5), want, rel=1e-6, what=f"slope_by_resolving({args}, 1e-5)")


@check("Re-solving really re-solves", category="edge", concept="calc.derivative",
       feedback="slope_by_resolving must compute the minimum variance afresh at rho + h and rho - h, with the weights that are "
       "optimal there; with a large step it then differs from the fixed-weight slope, by the second-order effect.")
def big_step(s):
    sd1, sd2, rho, h = 0.15, 0.10, 0.3, 0.2
    var = lambda r: ref_min(sd1, sd2, r)[1]
    expect.close(s.call("slope_by_resolving", sd1, sd2, rho, h), (var(rho + h) - var(rho - h)) / (2 * h), rel=1e-6,
                 what="slope_by_resolving(0.15, 0.10, 0.3, 0.2)")
