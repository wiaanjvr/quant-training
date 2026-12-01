import numpy as np
from scipy import stats

from qcheck import check, expect

PENHALLOW = ([-0.10, 0.00, 0.06, 0.12, 0.19], [0.10, 0.20, 0.35, 0.25, 0.10])
COBHAM = ([-0.46, -0.15, 0.08, 0.12, 0.16], [0.05, 0.10, 0.30, 0.35, 0.20])
FUNDS = {"PENHALLOW": PENHALLOW, "COBHAM": COBHAM}


def mvsk(values, probs):
    """Mean, variance, skewness and excess kurtosis from scipy's discrete distribution."""
    return [float(x) for x in stats.rv_discrete(values=(values, probs)).stats(moments="mvsk")]


@check("The variances weigh squared deviations by their probabilities", concept="prob.variance",
       feedback="The variance is E[(X - mu)^2]: each squared deviation from the mean, weighted by that scenario's "
       "probability. `np.var(values)` treats the five scenarios as equally likely, which they are not.")
def variances(s):
    for name, (v, p) in FUNDS.items():
        expect.close(s.call("variance", v, p), mvsk(v, p)[1], kind="closed_form", what=f"variance(*{name})")


@check("Standard deviations: 0.0766 and 0.146", concept="prob.standard_deviation",
       feedback="The standard deviation is the square root of the variance, which puts it back in the units of a "
       "return.")
def sds(s):
    for name, (v, p) in FUNDS.items():
        expect.close(s.call("std_dev", v, p), mvsk(v, p)[1] ** 0.5, kind="closed_form", what=f"std_dev(*{name})")


@check("Shifting and scaling: Var(aX + b) = a^2 Var(X)", category="numerical", concept="prob.variance",
       feedback="Adding a constant to every value must leave the variance unchanged, and multiplying every value by a "
       "must multiply it by a squared. If either fails, the deviations are not measured from the mean of the values "
       "you were given.")
def affine(s):
    v, p = PENHALLOW
    base = mvsk(v, p)[1]
    shifted = [x + 0.03 for x in v]
    scaled = [1.5 * x - 0.02 for x in v]
    expect.close(s.call("variance", shifted, p), base, kind="closed_form", what="variance(values + 0.03, probs)")
    expect.close(s.call("variance", scaled, p), 2.25 * base, kind="closed_form", what="variance(1.5 * values - 0.02, probs)")
    expect.close(s.call("std_dev", scaled, p), 1.5 * base**0.5, kind="closed_form", what="std_dev(1.5 * values - 0.02, probs)")


@check("Skewness: -0.40 and -2.47", concept="prob.moments",
       feedback="Skewness is E[(X - mu)^3] divided by the standard deviation cubed. Cubing keeps the sign, so a "
       "long left tail gives a negative number.")
def skews(s):
    for name, (v, p) in FUNDS.items():
        expect.close(s.call("skewness", v, p), mvsk(v, p)[2], kind="closed_form", what=f"skewness(*{name})")


@check("Excess kurtosis: -0.10 and 5.53", concept="prob.moments",
       feedback="Kurtosis is E[(X - mu)^4] divided by the variance squared; a normal distribution's is 3, so the "
       "excess kurtosis subtracts 3. If your answers are 3 too large, the subtraction is missing.")
def kurts(s):
    for name, (v, p) in FUNDS.items():
        expect.close(s.call("excess_kurtosis", v, p), mvsk(v, p)[3], kind="closed_form", what=f"excess_kurtosis(*{name})")


@check("A fair coin between two returns: no skew, excess kurtosis -2", category="edge", concept="prob.moments",
       feedback="Two equally likely values are symmetric about their mean, so the skewness is 0, and every outcome is "
       "exactly one standard deviation away, so the kurtosis is 1 and the excess kurtosis -2: the thinnest tails "
       "any distribution can have.")
def two_point(s):
    expect.close(s.call("skewness", [-0.04, 0.10], [0.5, 0.5]), 0.0, tol=1e-12, what="skewness([-0.04, 0.10], [0.5, 0.5])")
    expect.close(s.call("excess_kurtosis", [-0.04, 0.10], [0.5, 0.5]), -2.0, kind="closed_form",
                 what="excess_kurtosis([-0.04, 0.10], [0.5, 0.5])")


@check("Shape does not depend on units, and a mirror image flips the skew", category="numerical", concept="prob.moments",
       feedback="Skewness and kurtosis are measured in units of the standard deviation, so multiplying every value by "
       "a positive number changes neither; negating the values reflects the distribution and changes the sign of the "
       "skewness only.")
def invariance(s):
    v, p = COBHAM
    _, _, sk, ku = mvsk(v, p)
    expect.close(s.call("skewness", [100 * x for x in v], p), sk, kind="closed_form", what="skewness(100 * values, probs)")
    expect.close(s.call("excess_kurtosis", [100 * x + 5 for x in v], p), ku, kind="closed_form",
                 what="excess_kurtosis(100 * values + 5, probs)")
    expect.close(s.call("skewness", [-x for x in v], p), -sk, kind="closed_form", what="skewness(-values, probs)")


@check("Probabilities that are not a distribution are rejected", category="edge", concept="prob.variance",
       feedback="A random variable's probabilities are non-negative, add up to 1 and come one per value. Anything "
       "else is a mistake in the inputs: raise ValueError rather than return a number.")
def invalid(s):
    for name in ("variance", "std_dev", "skewness", "excess_kurtosis"):
        f = s.fn(name)
        expect.raises(ValueError, f, [0.01, 0.02], [0.5, 0.4], what=f"{name}([0.01, 0.02], [0.5, 0.4])")
        expect.raises(ValueError, f, [0.01, 0.02], [1.1, -0.1], what=f"{name}([0.01, 0.02], [1.1, -0.1])")
        expect.raises(ValueError, f, [0.01, 0.02, 0.03], [0.5, 0.5], what=f"{name}(three values, two probabilities)")


@check("A certain return has zero variance and no defined shape", category="edge", concept="prob.moments",
       feedback="A variable that takes one value with certainty has variance 0. Skewness and kurtosis divide by a "
       "power of the standard deviation, so they are undefined there: raise ValueError instead of dividing by zero.")
def constant(s):
    expect.close(s.call("variance", [0.03, 0.03], [0.4, 0.6]), 0.0, tol=1e-15, what="variance([0.03, 0.03], [0.4, 0.6])")
    expect.close(s.call("variance", [0.05, 0.2], [1.0, 0.0]), 0.0, tol=1e-15, what="variance([0.05, 0.2], [1.0, 0.0])")
    expect.raises(ValueError, s.fn("skewness"), [0.05, 0.2], [1.0, 0.0], what="skewness([0.05, 0.2], [1.0, 0.0])")
    expect.raises(ValueError, s.fn("excess_kurtosis"), [0.05, 0.2], [1.0, 0.0], what="excess_kurtosis([0.05, 0.2], [1.0, 0.0])")
