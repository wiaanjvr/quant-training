import math

from qcheck import check, expect


def reference_growth(position, probability, upside, downside):
    return float(
        probability * math.log(1 + position * upside)
        + (1 - probability) * math.log(1 - position * downside)
    )


def reference_kelly(probability, upside, downside, cap):
    return float(min(cap, max(0.0, probability / downside - (1 - probability) / upside)))


@check("Expected log growth on a balanced trial", concept="calc.exp_log",
       feedback="Use the natural log of both wealth multipliers, 1 + f x upside and 1 - f x downside, weighted by their probabilities.")
def growth_balanced(s):
    expect.close(
        s.call("log_growth", 0.20, 0.55, 0.10, 0.10),
        reference_growth(0.20, 0.55, 0.10, 0.10),
        tol=1e-12,
        what="log_growth(0.20, 0.55, 0.10, 0.10)",
    )


@check("Expected log growth with asymmetric payoffs", category="numerical", concept="port.arithmetic_geometric",
       feedback="The win and loss multipliers use the position, while the probabilities weight their logarithms. Do not add the arithmetic returns directly.")
def growth_asymmetric(s):
    expect.close(
        s.call("log_growth", 0.08, 0.63, 0.18, 0.09),
        reference_growth(0.08, 0.63, 0.18, 0.09),
        rel=1e-12,
        tol=1e-12,
        what="log_growth(0.08, 0.63, 0.18, 0.09)",
    )


@check("The position at ruin is invalid", category="edge", concept="calc.jensen",
       feedback="A log wealth multiplier cannot be at or below zero when the loss has positive probability. Reject a position with f x downside at least one.")
def at_ruin(s):
    expect.raises(
        ValueError,
        s.fn("log_growth"),
        5.0,
        0.60,
        0.10,
        0.20,
        what="log_growth(5.0, 0.60, 0.10, 0.20)",
    )


@check("The binary stationary point", concept="calc.stationary_points",
       feedback="Differentiate expected log growth: solve p x upside / (1 + f x upside) minus (1 - p) x downside / (1 - f x downside) = 0.")
def asymmetric_kelly(s):
    expected = reference_kelly(0.56, 0.12, 0.15, 1.0)
    got = s.call("kelly_size", 0.56, 0.12, 0.15)
    expect.is_type(got, (float,), what="kelly_size(0.56, 0.12, 0.15)")
    expect.close(got, expected, rel=1e-12, what="kelly_size(0.56, 0.12, 0.15)")


@check("A non-positive edge sizes to zero", category="edge", concept="prob.expectation",
       feedback="When p x upside - (1 - p) x downside is not positive, the best allowed long-only position is zero.")
def no_edge(s):
    expect.close(s.call("kelly_size", 0.49, 0.10, 0.10), 0.0, tol=0, what="kelly_size(0.49, 0.10, 0.10)")
    expect.close(s.call("kelly_size", 0.0, 0.20, 0.10), 0.0, tol=0, what="kelly_size(0.0, 0.20, 0.10)")


@check("The cap limits the full size", category="edge", concept="opt.kelly",
       feedback="Kelly is a model optimum, not permission to ignore the mandate: return min(cap, max(0, raw Kelly)).")
def capped(s):
    expect.close(s.call("kelly_size", 0.53, 0.10, 0.10, 0.15), 0.15, tol=1e-12,
                 what="kelly_size(0.53, 0.10, 0.10, 0.15)")


@check("Fractional Kelly is then capped", concept="opt.fractional_kelly",
       feedback="First multiply the full size by the chosen fraction; then apply the cap to the final position.")
def fractional(s):
    expect.close(s.call("fractional_size", 0.80, 0.25, 0.50), 0.20, tol=1e-12,
                 what="fractional_size(0.80, 0.25, 0.50)")
    expect.close(s.call("fractional_size", 0.80, 0.25, 0.10), 0.10, tol=1e-12,
                 what="fractional_size(0.80, 0.25, 0.10)")
    expect.close(s.call("fractional_size", 0.80, 0.0, 1.0), 0.0, tol=0,
                 what="fractional_size(0.80, 0.0, 1.0)")


@check("Functions have useful documentation", category="quality", concept="opt.kelly",
       feedback="A sizing rule is a control for real money. Each public function needs a concise docstring describing its role.")
def documentation(s):
    expect.true(s.has_docstring("log_growth"), "log_growth needs a docstring.")
    expect.true(s.has_docstring("kelly_size"), "kelly_size needs a docstring.")
    expect.true(s.has_docstring("fractional_size"), "fractional_size needs a docstring.")
