from qcheck import check, expect


@check("CPIT's year: price, NAV and the discount", concept="fin.etf_mechanics",
       feedback="The discount effect is the change in (1 + premium): (price_end / nav_end) / (price_start / nav_start) - 1. It is a ratio of growth factors, not a difference of returns.")
def cpit(s):
    result = s.call("trust_returns", 1.1455, 1.2649, 1.2710, 1.3793)
    expect.true(isinstance(result, tuple) and len(result) == 3, f"`trust_returns(...)` should return three numbers in a tuple; it returned {result!r}.")
    price, nav, effect = result
    expect.close(price, 1.2710 / 1.1455 - 1, kind="closed_form", what="price_return")
    expect.close(nav, 1.3793 / 1.2649 - 1, kind="closed_form", what="nav_return")
    expect.close(effect, (1.2710 / 1.3793) / (1.1455 / 1.2649) - 1, kind="closed_form", what="discount_effect")


@check("An unchanged discount adds nothing", category="edge", concept="fin.pooled_vehicles")
def unchanged(s):
    _, _, effect = s.call("trust_returns", 0.90, 1.00, 0.99, 1.10)
    expect.close(effect, 0.0, tol=1e-12, what="discount_effect when the discount stays at 10%")


@check("A widening discount costs the shareholder", concept="fin.etf_mechanics",
       feedback="When the discount widens, the shares do worse than the assets: the effect is negative.")
def widening(s):
    price, nav, effect = s.call("trust_returns", 1.20, 1.30, 1.10, 1.32)
    expect.close(effect, (1.10 / 1.32) / (1.20 / 1.30) - 1, kind="closed_form", what="discount_effect")
    expect.true(effect < 0, "A wider discount should give a negative effect.")
