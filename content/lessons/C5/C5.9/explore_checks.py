from qcheck import check, expect


@check("A small edge, quarter Kelly")
def e1(s):
    expect.true(
        abs(float(s.var("probability")) - 0.51) < 1e-12
        and abs(float(s.var("kelly_scale")) - 0.25) < 1e-12,
        "Set probability = 0.51 and kelly_scale = 0.25.",
    )
    expect.close(float(s.var("recommended")), 0.05, tol=1e-12, what="recommended")


@check("The mandate cap binds")
def e2(s):
    expect.true(
        abs(float(s.var("probability")) - 0.53) < 1e-12
        and abs(float(s.var("kelly_scale")) - 1.0) < 1e-12,
        "Set probability = 0.53 and kelly_scale = 1.0.",
    )
    expect.close(float(s.var("recommended")), 0.15, tol=1e-12, what="recommended")


@check("No size for a negative edge")
def e3(s):
    expect.true(
        abs(float(s.var("probability")) - 0.49) < 1e-12,
        "Set probability = 0.49.",
    )
    expect.true(float(s.var("raw_kelly")) < 0, "The arithmetic edge is negative, so raw_kelly should be negative.")
    expect.close(float(s.var("recommended")), 0.0, tol=0, what="recommended")


@check("A tighter mandate controls the final size")
def e4(s):
    expect.true(
        abs(float(s.var("probability")) - 0.53) < 1e-12
        and abs(float(s.var("max_position")) - 0.02) < 1e-12,
        "Keep probability = 0.53 and set max_position = 0.02.",
    )
    expect.close(float(s.var("recommended")), 0.02, tol=1e-12, what="recommended")
