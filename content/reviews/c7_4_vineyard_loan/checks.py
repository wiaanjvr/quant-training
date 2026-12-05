import math

from qcheck import check, expect


@check("The vineyard's margin", concept="fi.credit_spread",
       feedback="The expected loss each year is the default intensity times the share lost, hazard x (1 - recovery).")
def margin(s):
    s.expect_call("fair_spread", 0.03, 0.5, returns=0.015, tol=1e-12)
    s.expect_call("fair_spread", 0.05, 0.4, returns=0.03, tol=1e-12)


@check("Default year by year", concept="fi.default_probability",
       feedback="Seen from today, default in year k needs survival to k - 1 and failure before k: exp(-h (k - 1)) - exp(-h k). "
       "These add up to 1 - exp(-h x years), not to h x years.")
def by_year(s):
    got = s.call("default_by_year", 0.03, 5)
    want = [math.exp(-0.03 * (k - 1)) - math.exp(-0.03 * k) for k in range(1, 6)]
    expect.seq_close(got, want, tol=1e-12, what="default_by_year(0.03, 5)")
    expect.close(sum(got), 1 - math.exp(-0.15), tol=1e-12, what="sum(default_by_year(0.03, 5))")


@check("No hazard, no default", category="edge", concept="fi.default_probability",
       feedback="With a hazard of zero, survival is certain: every year's probability is 0, and the margin is 0.")
def zero(s):
    expect.seq_close(s.call("default_by_year", 0.0, 3), [0.0, 0.0, 0.0], tol=1e-15, what="default_by_year(0.0, 3)")
    s.expect_call("fair_spread", 0.0, 0.4, returns=0.0, tol=1e-15)
