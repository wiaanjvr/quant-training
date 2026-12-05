from qcheck import check, expect


@check("At 99%")
def e1(s):
    expect.true(abs(float(s.var("confidence")) - 0.99) < 1e-12 and s.var("model") == "historical",
                'Set confidence = 0.99 with model = "historical" and run again.')


@check("The EWMA model")
def e2(s):
    expect.true(s.var("model") == "ewma" and abs(float(s.var("confidence")) - 0.95) < 1e-12,
                'Set model = "ewma" with confidence = 0.95 and run again.')


@check("The index's 99% Expected Shortfall")
def e3(s):
    expect.close(float(s.var("es_99")), 0.037230, tol=5e-4, what="es_99")


@check("A likelier default")
def e4(s):
    expect.true(abs(float(s.var("p_default")) - 0.06) < 1e-12, "Set p_default = 0.06 and run again.")
