import math
from statistics import NormalDist

from qcheck import check, expect, short


def ref_lower(k, n, confidence):
    p = k / n
    z = NormalDist().inv_cdf((1 + confidence) / 2)
    return float(
        (
            p
            + z * z / (2 * n)
            - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
        )
        / (1 + z * z / n)
    )


def ref_kelly(p, upside, downside):
    return max(0.0, p / downside - (1 - p) / upside)


@check("Wilson's lower bound: Tobias's ledger", concept="opt.sizing_rules",
       feedback="Wilson uses the normal quantile at (1 + confidence) / 2, a normalised centre and the quadratic interval radius. It does not add and subtract a plain standard error.")
def wilson_tobias(s):
    expect.close(s.call("wilson_lower", 40, 60, 0.90), ref_lower(40, 60, 0.90), tol=1e-12,
                 what="wilson_lower(40, 60, 0.90)")


@check("Wilson at its boundaries and for another confidence", category="edge", concept="opt.sizing_rules",
       feedback="The interval must remain in [0, 1] at zero and at all successes, and the confidence changes the normal quantile.")
def wilson_edges(s):
    for k in (0, 1, 29, 30):
        got = s.call("wilson_lower", k, 30, 0.95)
        expect.true(0 <= got <= 1, f"wilson_lower({k}, 30, 0.95) should stay inside [0, 1].")
        expect.close(got, ref_lower(k, 30, 0.95), tol=1e-12, what=f"wilson_lower({k}, 30, 0.95)")


@check("Tobias's recommendation is quarter lower-bound Kelly", concept="opt.fractional_kelly",
       feedback="Compute Kelly at the Wilson lower hit rate, multiply by one quarter, then compare that with the position cap and the portfolio-loss limit.")
def tobias(s):
    got = s.call("position_recommendation", 40, 60, 0.12, 0.15, 0.15, 0.03, 0.25, 0.90)
    expect.true(isinstance(got, dict), f"position_recommendation(...) should return a dict; it returned {short(got)}.")
    keys = {"hit_rate", "lower_hit_rate", "point_kelly", "lower_kelly", "recommended", "binding"}
    expect.equal(set(got), keys, what="set(position_recommendation(...))")
    low = ref_lower(40, 60, 0.90)
    lower_kelly = ref_kelly(low, 0.12, 0.15)
    expect.close(got["hit_rate"], 2 / 3, tol=1e-12, what='position_recommendation(...)["hit_rate"]')
    expect.close(got["lower_hit_rate"], low, tol=1e-12, what='position_recommendation(...)["lower_hit_rate"]')
    expect.close(got["point_kelly"], ref_kelly(2 / 3, 0.12, 0.15), tol=1e-12,
                 what='position_recommendation(...)["point_kelly"]')
    expect.close(got["lower_kelly"], lower_kelly, tol=1e-12, what='position_recommendation(...)["lower_kelly"]')
    expect.close(got["recommended"], 0.25 * lower_kelly, tol=1e-12,
                 what='position_recommendation(...)["recommended"]')
    expect.equal(got["binding"], "kelly", what='position_recommendation(...)["binding"]')


@check("The Wilson lower edge can make the answer zero", category="edge", concept="prob.when_averages_fail",
       feedback="A point hit rate above one half can still have a lower interval below the payoff break-even. A zero recommendation is then the honest long-only result.")
def no_lower_edge(s):
    got = s.call("position_recommendation", 30, 60, 0.10, 0.10, 0.15, 0.03)
    expect.close(got["lower_kelly"], 0.0, tol=0, what='position_recommendation(30, 60, ...)["lower_kelly"]')
    expect.close(got["recommended"], 0.0, tol=0, what='position_recommendation(30, 60, ...)["recommended"]')
    expect.equal(got["binding"], "no_edge", what='position_recommendation(30, 60, ...)["binding"]')


@check("A mandate cap can bind first", category="edge", concept="opt.sizing_rules",
       feedback="Compare the fractional lower-bound Kelly size with max_position. Name the rule that actually controls the result.")
def position_cap(s):
    got = s.call("position_recommendation", 95, 100, 0.20, 0.10, 0.08, 0.05, 1.0, 0.90)
    expect.close(got["recommended"], 0.08, tol=1e-12, what="position-cap recommendation")
    expect.equal(got["binding"], "position", what="position-cap binding rule")


@check("A portfolio loss budget can bind first", category="edge", concept="opt.sizing_rules",
       feedback="The largest position allowed by a portfolio-loss limit L and downside d is L / d. Compare that with the other two candidates.")
def loss_budget(s):
    got = s.call("position_recommendation", 95, 100, 0.20, 0.10, 0.40, 0.01, 1.0, 0.90)
    expect.close(got["recommended"], 0.10, tol=1e-12, what="loss-budget recommendation")
    expect.equal(got["binding"], "loss_budget", what="loss-budget binding rule")


@check("An asymmetric payoff changes the break-even hit rate", category="numerical", concept="prob.expectation",
       feedback="Kelly at p is max(0, p / downside - (1 - p) / upside). Dividing by both payoffs is not interchangeable when they differ.")
def asymmetric(s):
    got = s.call("position_recommendation", 27, 40, 0.18, 0.09, 0.30, 0.10, 0.5, 0.95)
    low = ref_lower(27, 40, 0.95)
    point = ref_kelly(0.675, 0.18, 0.09)
    robust = ref_kelly(low, 0.18, 0.09)
    expect.close(got["point_kelly"], point, tol=1e-12, what="asymmetric point Kelly")
    expect.close(got["lower_kelly"], robust, tol=1e-12, what="asymmetric lower Kelly")
    candidates = [0.5 * robust, 0.30, 0.10 / 0.09]
    expect.close(got["recommended"], min(candidates), tol=1e-12, what="asymmetric recommendation")


@check("Invalid inputs are refused", category="edge", concept="opt.sizing_rules",
       feedback="Reject invalid counts, confidence, fraction, payoffs and limits with ValueError. Do not turn missing assumptions into a position.")
def invalid(s):
    expect.raises(ValueError, s.fn("wilson_lower"), 5, 4, 0.90, what="wilson_lower(5, 4, 0.90)")
    expect.raises(ValueError, s.fn("wilson_lower"), 2, 5, 1.0, what="wilson_lower(2, 5, 1.0)")
    expect.raises(
        ValueError,
        s.fn("position_recommendation"),
        4, 5, 0.1, 0.0, 0.15, 0.03,
        what="position_recommendation(..., downside=0)",
    )
    expect.raises(
        ValueError,
        s.fn("position_recommendation"),
        4, 5, 0.1, 0.1, -0.01, 0.03,
        what="position_recommendation(..., max_position=-0.01)",
    )


@check("Functions document the sizing policy", category="quality", concept="opt.sizing_rules",
       feedback="A colleague must be able to see what each function promises. Add concise docstrings to both public functions.")
def documentation(s):
    expect.true(s.has_docstring("wilson_lower"), "wilson_lower needs a docstring.")
    expect.true(s.has_docstring("position_recommendation"), "position_recommendation needs a docstring.")
