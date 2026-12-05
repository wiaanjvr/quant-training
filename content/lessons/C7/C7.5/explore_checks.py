from qcheck import check, expect


@check("months set to three")
def e1(s):
    expect.true(s.var("months") == 3, "Set months = 3 and run again.")


@check("inheritance_rand computed")
def e2(s):
    expect.close(s.var("inheritance_rand"), 80_224_333.57, tol=5.0, what="inheritance_rand")


@check("gold_1y computed")
def e3(s):
    expect.close(s.var("gold_1y"), 1955.8392, tol=0.01, what="gold_1y")


@check("carry_forward computed")
def e4(s):
    expect.close(s.var("carry_forward"), 17.8276, tol=0.0002, what="carry_forward")
