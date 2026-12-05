from qcheck import check, expect


@check("The Mokoenas' wheat", concept="deriv.futures_margining",
       feedback="The grain fetches the spot price; the short futures gain the start price minus the close price. Add them.")
def wheat(s):
    s.expect_call("hedged_price", 5840.0, 5520.0, 5410.0, returns=5730.0, tol=1e-9)
    s.expect_call("closing_basis", 5410.0, 5520.0, returns=-110.0, tol=1e-9)


@check("At expiry the basis is zero and the hedge is perfect", category="edge", concept="deriv.futures_margining",
       feedback="When spot and futures are the same price, the hedge delivers exactly the starting futures price.")
def expiry(s):
    s.expect_call("hedged_price", 5840.0, 6010.0, 6010.0, returns=5840.0, tol=1e-9)
    s.expect_call("closing_basis", 6010.0, 6010.0, returns=0.0, tol=1e-12)


@check("Start price plus closing basis, whatever the path", concept="deriv.futures_margining",
       feedback="S1 + F0 - F1 is F0 + (S1 - F1): the starting futures price plus the closing basis.")
def identity(s):
    for f0, f1, s1 in ((100.0, 120.0, 117.0), (100.0, 80.0, 83.5), (2500.0, 2610.0, 2600.0)):
        expect.close(s.call("hedged_price", f0, f1, s1), f0 + s.call("closing_basis", s1, f1), tol=1e-9,
                     what=f"hedged_price({f0}, {f1}, {s1})")
