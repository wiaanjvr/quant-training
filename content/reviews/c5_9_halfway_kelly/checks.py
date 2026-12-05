from qcheck import check, expect


@check("The Ashford half-Kelly cap", concept="opt.fractional_kelly",
       feedback="First take the long-only binary Kelly size, then multiply by one half. Only then apply the 7.5% position cap.")
def ashford(s):
    got = s.call("guardrail_size", 0.5625, 0.08, 0.10, 0.50, 0.075)
    expect.is_type(got, (float,), what="guardrail_size(0.5625, 0.08, 0.10, 0.50, 0.075)")
    expect.close(got, 0.075, tol=1e-12, what="guardrail_size(0.5625, 0.08, 0.10, 0.50, 0.075)")


@check("No positive size for a negative edge", category="edge", concept="opt.kelly",
       feedback="The full Kelly fraction is floored at zero before applying fractional Kelly; a positive conviction is not the same as positive expected growth.")
def no_edge(s):
    expect.close(s.call("guardrail_size", 0.49, 0.10, 0.10, 0.50, 1.0), 0.0, tol=0,
                 what="guardrail_size(0.49, 0.10, 0.10, 0.50, 1.0)")


@check("The cap, fraction and payoff asymmetry all matter", category="numerical", concept="opt.fractional_kelly",
       feedback="Use p / downside minus (1 - p) / upside; do not use equal payoffs unless the inputs are equal.")
def asymmetric(s):
    full = 0.60 / 0.12 - 0.40 / 0.18
    expect.close(s.call("guardrail_size", 0.60, 0.18, 0.12, 0.25, 0.20), 0.20, tol=1e-12,
                 what="guardrail_size(0.60, 0.18, 0.12, 0.25, 0.20)")
    expect.close(s.call("guardrail_size", 0.60, 0.18, 0.12, 0.01, 1.0), 0.01 * full, tol=1e-12,
                 what="guardrail_size(..., fraction=0.01)")


@check("Invalid guardrails are refused", category="edge", concept="opt.kelly",
       feedback="Validate probability, both payoffs, the fraction and the cap before returning a size.")
def invalid(s):
    expect.raises(ValueError, s.fn("guardrail_size"), 1.1, 0.10, 0.10, 0.5, 0.1,
                  what="guardrail_size(probability=1.1)")
    expect.raises(ValueError, s.fn("guardrail_size"), 0.6, 0.10, 0.0, 0.5, 0.1,
                  what="guardrail_size(downside=0)")
