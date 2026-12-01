import numpy as np

from qcheck import check, expect, short

X = np.array([0.055, 0.025, 12_000.0])
NAMES = ["annual return", "inflation", "contribution"]


def pot(x, years=20):
    """The projection written as a loop over the years, accepting complex inputs for the complex step."""
    r, i, a = x
    return sum(a * (1 + i) ** (k - 1) * (1 + r) ** (years - k) for k in range(1, years + 1)) / (1 + i) ** years


def exact_gradient(x):
    out = []
    for j in range(3):
        z = [complex(v) for v in x]
        z[j] += 1e-30j
        out.append(pot(z).imag / 1e-30)
    return np.array(out)


@check("gradient: one partial derivative per input, with a relative step", concept="calc.partial_derivatives",
       feedback="Move one input at a time, by h times that input, and divide the central difference by twice the step "
       "you actually took. Each partial is compared with an exact derivative to one part in a million.")
def grad(s):
    got = s.call("gradient", lambda v: float(pot(v).real), X.copy(), 1e-6)
    expect.true(isinstance(got, np.ndarray) and got.shape == (3,), f"`gradient(real_pot, x, 1e-6)` should be an array of three partials, but it is {short(got)}.")
    for j, want in enumerate(exact_gradient(X)):
        expect.close(float(got[j]), float(want), kind="numerical", what=f"gradient(real_pot, x, 1e-6)[{j}]")


@check("elasticities: per cent per per cent", concept="calc.gradient",
       feedback="Multiply each partial derivative by its input and divide by the function's value. The pot is "
       "proportional to the contribution, so that elasticity must be 1.")
def elastic(s):
    got = s.call("elasticities", lambda v: float(pot(v).real), X.copy(), 1e-6)
    want = exact_gradient(X) * X / float(pot(X).real)
    for j in range(3):
        expect.close(float(got[j]), float(want[j]), kind="numerical", what=f"elasticities(real_pot, x, 1e-6)[{j}]")
    expect.close(float(got[2]), 1.0, kind="numerical", what="elasticities(real_pot, x, 1e-6)[2]")


@check("most_important compares elasticities, not raw slopes", concept="calc.gradient",
       feedback="The raw partial in the return is in pounds per unit of return and the contribution's in pounds per "
       "pound: different units. Rank the inputs by the absolute value of their elasticities.")
def ranking(s):
    want = NAMES[int(np.argmax(np.abs(exact_gradient(X) * X)))]
    expect.equal(s.call("most_important", lambda v: float(pot(v).real), X.copy(), 1e-6, NAMES), want, what="most_important(real_pot, x, 1e-6, NAMES)")
    other = np.array([0.01, 0.06, 12_000.0])
    want = NAMES[int(np.argmax(np.abs(exact_gradient(other) * other)))]
    expect.equal(s.call("most_important", lambda v: float(pot(v).real), other.copy(), 1e-6, NAMES), want,
                 what="most_important(real_pot, [0.01, 0.06, 12000], 1e-6, NAMES)")
