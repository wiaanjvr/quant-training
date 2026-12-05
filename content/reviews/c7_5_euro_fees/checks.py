from qcheck import check, expect


def ref(amount, s, rg, re, days):
    return amount * s * (1 + rg * days / 365) / (1 + re * days / 360)


@check("The Whitcombes' fees", concept="deriv.fx_forwards",
       feedback="Grow the spot by sterling interest (ACT/365) and shrink it by euro interest (ACT/360), then multiply by the euros.")
def fees(s):
    s.expect_call("fees_in_sterling", 68_000, 0.8650, 0.0324, 0.0215, 273, returns=ref(68_000, 0.8650, 0.0324, 0.0215, 273), tol=0.005)


@check("Day counts follow each currency", category="edge", concept="deriv.fx_forwards",
       feedback="Equal rates do not give the spot rate here: a sterling year has 365 days and a euro year 360, so the same "
       "quoted rate earns more in euros over the same days.")
def day_counts(s):
    s.expect_call("fees_in_sterling", 10_000, 0.86, 0.03, 0.03, 180, returns=ref(10_000, 0.86, 0.03, 0.03, 180), tol=1e-6)


@check("Zero rates leave spot unchanged", concept="deriv.fx_forwards",
       feedback="With no interest on either side there is nothing to carry: the forward is the spot rate.")
def flat(s):
    s.expect_call("fees_in_sterling", 50_000, 0.87, 0.0, 0.0, 90, returns=43_500.0, tol=1e-6)
