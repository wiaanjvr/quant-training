from qcheck import check, expect


@check("every set to 21")
def e1(s):
    expect.true(s.var("every") == 21, "Set every = 21 and run again.")


@check("hedge_vol set to 0.20")
def e2(s):
    expect.true(abs(s.var("hedge_vol") - 0.20) < 1e-12 and abs(s.var("path_vol") - 0.2659) < 1e-12,
                "Set hedge_vol = 0.20 and keep path_vol at 0.2659.")


@check("face_2056 computed")
def e3(s):
    expect.close(s.var("face_2056"), 100 * 5129 / 0.1707, tol=5.0, what="face_2056")


@check("environment set to high_volatility")
def e4(s):
    expect.true(s.var("environment") == "high_volatility", 'Set environment = "high_volatility" and run again.')
