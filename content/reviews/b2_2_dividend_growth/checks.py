from qcheck import check, expect


def ref_value(d0, r, g):
    return d0 * (1 + g) / (r - g)


def ref_slope(d0, r, g):
    """Complex-step derivative in g: exact to machine precision, independent of the quotient rule."""
    return ref_value(d0, r, complex(g, 1e-30)).imag / 1e-30


@check("The value of Eastmere Water's dividends", concept="calc.derivative",
       feedback="Next year's dividend is D0(1 + g); divide it by r - g.")
def value(s):
    expect.close(s.call("gordon_value", 3.3283, 0.07, 0.03), ref_value(3.3283, 0.07, 0.03), kind="closed_form",
                 what="gordon_value(3.3283, 0.07, 0.03)")


@check("growth_slope is the exact derivative", concept="calc.differentiation_rules",
       feedback="g is in the numerator and the denominator, so use the quotient rule: the numerator D0(1 + g) has "
       "derivative D0, the denominator r - g has derivative -1. The result simplifies to D0(1 + r)/(r - g) squared.")
def slope(s):
    for d0, r, g in [(3.3283, 0.07, 0.03), (1.20, 0.09, 0.05), (0.85, 0.08, -0.01)]:
        expect.close(s.call("growth_slope", d0, r, g), ref_slope(d0, r, g), kind="closed_form",
                     what=f"growth_slope({d0}, {r}, {g})")


@check("A tenth of a point of growth", concept="calc.derivative",
       feedback="0.1 percentage point is 0.001 as a decimal; to first order the value changes by the slope times 0.001.")
def tenth(s):
    expect.close(s.call("per_tenth_of_a_point", 3.3283, 0.07, 0.03), ref_slope(3.3283, 0.07, 0.03) * 0.001,
                 kind="closed_form", what="per_tenth_of_a_point(3.3283, 0.07, 0.03)")


@check("Growth at or above the required return has no value", category="edge", concept="calc.derivative",
       feedback="At g = r the formula divides by zero and above it the value is negative: the stream is worth more "
       "than any finite amount. Raise `ValueError`.")
def domain(s):
    expect.raises(ValueError, s.fn("gordon_value"), 3.3283, 0.07, 0.07, what="gordon_value(3.3283, 0.07, 0.07)")
    expect.raises(ValueError, s.fn("growth_slope"), 3.3283, 0.07, 0.08, what="growth_slope(3.3283, 0.07, 0.08)")
