from qcheck import check, expect


@check("Equal weights")
def e1(s):
    expect.true(s.var("equal_weights") is True, "Set equal_weights = True and run again.")


@check("limit_banks_miners computed")
def e2(s):
    expect.close(s.var("limit_banks_miners"), 0.144959, tol=1e-4, what="limit_banks_miners")


@check("systematic_vol computed")
def e3(s):
    expect.true(s.var("equal_weights") is False, "Use the family's own weights (equal_weights = False).")
    expect.close(s.var("systematic_vol"), 0.11744, tol=1e-4, what="systematic_vol")


@check("first_component_share computed")
def e4(s):
    expect.true(s.var("equal_weights") is False, "Use the family's own weights (equal_weights = False).")
    expect.close(s.var("first_component_share"), 0.938023, tol=1e-4, what="first_component_share")
