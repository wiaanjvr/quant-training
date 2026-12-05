from qcheck import check, expect


@check("Means shrunk towards equilibrium")
def e1(s):
    tau = s.var("tau")
    expect.true(tau is not None and abs(float(tau) - 0.02) < 1e-12 and float(s.var("kappa")) == 0
                and float(s.var("perturb")) == 0 and s.var("quarter") == "2026-09-30",
                "Set tau = 0.02 for the quarter 2026-09-30, with kappa and perturb at 0.")


@check("A quarter of a standard error")
def e2(s):
    expect.true(abs(float(s.var("perturb")) - 0.25) < 1e-12 and s.var("tau") is None and float(s.var("kappa")) == 0,
                "Set perturb = 0.25 with tau = None and kappa = 0.")


@check("A large uncertainty set")
def e3(s):
    expect.true(float(s.var("kappa")) >= 3 and s.var("tau") is None and float(s.var("perturb")) == 0,
                "Set kappa = 3 with tau = None and perturb = 0.")


@check("A stitched matrix, repaired")
def e4(s):
    expect.true(float(s.var("noise_corr")) >= 0.3 and s.var("repair") is True,
                "Set noise_corr = 0.4, run, then set repair = True.")
