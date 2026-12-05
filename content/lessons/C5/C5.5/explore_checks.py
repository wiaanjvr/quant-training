from qcheck import check, expect


@check("Full confidence")
def e1(s):
    expect.true(float(s.var("confidence")) == 1.0 and s.var("long") == "QLN" and s.var("short") == "BWS",
                "Set confidence = 1.0 for the QLN over BWS view.")


@check("A fifth of the confidence")
def e2(s):
    expect.true(abs(float(s.var("confidence")) - 0.2) < 1e-12 and s.var("short") == "BWS", "Set confidence = 0.2.")


@check("A different tau")
def e3(s):
    expect.true(float(s.var("tau")) == 0.5, "Set tau = 0.5.")


@check("Sable Therapeutics' equilibrium beta")
def e4(s):
    expect.close(float(s.var("beta_eq_sbt")), 1.3843, tol=2e-3, what="beta_eq_sbt")
