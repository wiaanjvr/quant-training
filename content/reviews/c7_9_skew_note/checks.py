from qcheck import check, expect

SMILE = {75_800: 0.241, 80_000: 0.220, 84_200: 0.203, 88_400: 0.189, 92_600: 0.178}


@check("This month's skew", concept="deriv.vol_smile",
       feedback="The strikes nearest 90% and 110% of 84,200 are 75,800 and 92,600: 100 x (0.241 - 0.178).")
def month(s):
    s.expect_call("skew_points", SMILE, 84_200, returns=6.3, tol=1e-9)


@check("A flat smile, and nearest strikes", category="edge", concept="deriv.vol_smile",
       feedback="With one volatility at every strike the skew is zero; with strikes off the 90% and 110% marks, use the nearest.")
def flat(s):
    s.expect_call("skew_points", {90.0: 0.2, 100.0: 0.2, 110.0: 0.2}, 100.0, returns=0.0, tol=1e-12)
    s.expect_call("skew_points", {85.0: 0.30, 92.0: 0.27, 100.0: 0.25, 108.0: 0.23, 115.0: 0.22}, 100.0, returns=4.0, tol=1e-9)


@check("Steepening", concept="deriv.vol_smile",
       feedback="Steepened means the new skew exceeds the old by more than the threshold.")
def steep(s):
    s.expect_call("steepened", 5.1, 6.3, returns=True)
    s.expect_call("steepened", 5.1, 5.4, returns=False)
    s.expect_call("steepened", 5.1, 4.0, returns=False)
