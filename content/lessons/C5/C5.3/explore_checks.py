from qcheck import check, expect


@check("Equal capital in the three funds")
def e1(s):
    w = dict(s.var("weights"))
    expect.true(all(abs(float(w.get(f, 0)) - float(w.get("MWEI", 0))) < 1e-9 for f in ("SGBE", "KGLD")) and float(w.get("MWEI", 0)) > 0
                and s.var("use_stress") is False, "Set the three weights equal (for example 1/3 each), with use_stress = False.")


@check("The marginal contribution by finite difference")
def e2(s):
    expect.close(float(s.var("mrc_mwei")), 0.16355, tol=2e-4, what="mrc_mwei")


@check("The 60/40 on stress days")
def e3(s):
    w = dict(s.var("weights"))
    expect.true(s.var("use_stress") is True and abs(float(w.get("MWEI", 0)) - 0.6) < 1e-9 and abs(float(w.get("SGBE", 0)) - 0.4) < 1e-9,
                "Set use_stress = True with the 60/40 weights.")


@check("The ERC weights on stress days")
def e4(s):
    w = dict(s.var("weights"))
    expect.true(s.var("use_stress") is True and abs(float(w.get("MWEI", 0)) - 0.1903) < 0.001
                and abs(float(w.get("SGBE", 0)) - 0.6538) < 0.001, "Set weights to the full-period ERC weights with use_stress = True.")
