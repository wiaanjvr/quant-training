import math

from qcheck import check, expect


@check("The nightly run", concept="deriv.monte_carlo_pricing",
       feedback="The standard error falls like 1/sqrt(n), so n = pilot_paths x (pilot_se / target_se)^2, rounded up.")
def nightly(s):
    expect.close(s.call("paths_needed", 0.31, 20_000, 0.05), 768_800, tol=0, what="paths_needed(0.31, 20000, 0.05)")


@check("Halving the error takes four times the paths; partial paths round up", category="edge", concept="deriv.monte_carlo_pricing",
       feedback="Square the ratio of standard errors, and round up: a whole number of paths at least that large.")
def law(s):
    expect.close(s.call("paths_needed", 0.2, 10_000, 0.1), 40_000, tol=0, what="paths_needed(0.2, 10000, 0.1)")
    expect.close(s.call("paths_needed", 0.3, 1_000, 0.07), math.ceil(1000 * (0.3 / 0.07) ** 2), tol=0, what="paths_needed(0.3, 1000, 0.07)")
    pilot_se = 0.1 * math.sqrt(1 + 4e-11)
    expect.close(s.call("paths_needed", pilot_se, 10_000, 0.1), 10_001, tol=0,
                 what="paths_needed(...) just above an integer boundary")


@check("The pilot's band", concept="deriv.monte_carlo_pricing",
       feedback="Return (price - z se, price + z se), with z = 1.96 unless another is given.")
def pilot(s):
    s.expect_call("band", 97.42, 0.31, returns=(97.42 - 1.96 * 0.31, 97.42 + 1.96 * 0.31), tol=1e-9)
    s.expect_call("band", 10.0, 0.5, z=4.0, returns=(8.0, 12.0), tol=1e-9)
