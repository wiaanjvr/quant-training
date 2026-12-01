from qcheck import check, expect


def ref_payoff(kind, spot, strike):
    if kind == "forward":
        return spot - strike
    if kind == "call":
        return spot - strike if spot > strike else 0.0
    return strike - spot if spot < strike else 0.0


def ref_profit(legs, spot):
    return sum(leg["quantity"] * (ref_payoff(leg["kind"], spot, leg["strike"]) - leg.get("premium", 0.0)) for leg in legs)


@check("PAYOFFS gives a long position's payoff for each kind", concept="fin.derivative_payoffs",
       feedback="A forward pays spot minus strike, which can be negative. A call pays spot minus strike only when that is positive; a put pays strike minus spot only when that is positive.")
def payoffs(s):
    table = s.var("PAYOFFS")
    expect.true(isinstance(table, dict) and {"forward", "call", "put"} <= set(table), "`PAYOFFS` should be a dict with the keys 'forward', 'call' and 'put'.")
    for kind in ("forward", "call", "put"):
        for spot in (52.0, 60.0, 71.5):
            expect.close(table[kind](spot, 60.0), ref_payoff(kind, spot, 60.0), tol=1e-12, what=f"PAYOFFS['{kind}']({spot}, 60.0)")


@check("A long call pays its premium whatever happens", concept="fin.derivative_payoffs",
       feedback="Profit is quantity x (payoff - premium). Out of the money, a bought call loses exactly the premium on every unit.")
def long_call(s):
    leg = {"kind": "call", "strike": 60.0, "quantity": 1_000, "premium": 2.5}
    s.expect_call("leg_profit", dict(leg), 55.0, returns=-2_500.0, tol=1e-9)
    s.expect_call("leg_profit", dict(leg), 66.0, returns=3_500.0, tol=1e-9)


@check("A sold put keeps the premium until the price falls below the strike", concept="fin.derivative_payoffs",
       feedback="A seller has a negative quantity: it receives the premium and pays the payoff. Below the strike, the seller pays strike minus spot on every unit.")
def short_put(s):
    leg = {"kind": "put", "strike": 50.0, "quantity": -500, "premium": 1.6}
    s.expect_call("leg_profit", dict(leg), 55.0, returns=800.0, tol=1e-9)
    s.expect_call("leg_profit", dict(leg), 44.0, returns=-2_200.0, tol=1e-9)


@check("A short forward gains when the price falls", category="edge", concept="fin.derivative_payoffs")
def short_forward(s):
    s.expect_call("leg_profit", {"kind": "forward", "strike": 60.0, "quantity": -1_000}, 57.0, returns=3_000.0, tol=1e-9)


@check("A missing premium counts as zero", category="edge", concept="fin.derivative_payoffs")
def no_premium(s):
    s.expect_call("leg_profit", {"kind": "put", "strike": 1_900.0, "quantity": 100}, 1_797.26, returns=100 * (1_900.0 - 1_797.26), tol=1e-6)


@check("An unknown kind raises ValueError naming it", category="edge", concept="py.conditionals",
       feedback="A swap or a typo must not be priced as something else. Check the kind before looking it up, and raise ValueError with the kind in the message.")
def unknown(s):
    fn = s.fn("leg_profit")
    try:
        fn({"kind": "swaption", "strike": 1.0, "quantity": 1}, 1.0)
    except ValueError as exc:
        expect.true("swaption" in str(exc), f"The message should name the kind; it says {str(exc)!r}.")
        return
    except Exception as exc:
        expect.true(False, f"`leg_profit` raised {type(exc).__name__} for an unknown kind, not ValueError.")
    expect.true(False, "`leg_profit` returned a value for the kind 'swaption'; it should raise ValueError.")


COLLAR = [
    {"kind": "forward", "strike": 60.0, "quantity": 1_000},
    {"kind": "put", "strike": 55.0, "quantity": 1_000, "premium": 2.10},
    {"kind": "call", "strike": 70.0, "quantity": -1_000, "premium": 1.90},
]


@check("A collar's table: every leg at every spot, in order", concept="py.comprehensions",
       feedback="Each row is (spot, total), where the total adds every leg's profit at that spot. Keep the spots in the order given.")
def collar(s):
    spots = [45.0, 55.0, 60.0, 70.0, 80.0]
    table = s.call("profit_table", [dict(leg) for leg in COLLAR], list(spots))
    expect.equal([row[0] for row in table], spots, what="the spots in profit_table(...)")
    for row, spot in zip(table, spots):
        expect.true(isinstance(row, tuple), f"Each row should be a tuple (spot, profit); got {row!r}.")
        expect.close(row[1], ref_profit(COLLAR, spot), tol=1e-6, what=f"the collar's profit at {spot}")


@check("A straddle profits from a move either way", concept="fin.derivative_payoffs")
def straddle(s):
    legs = [{"kind": "call", "strike": 1_800.0, "quantity": 100, "premium": 45.0},
            {"kind": "put", "strike": 1_800.0, "quantity": 100, "premium": 40.0}]
    spots = [1_650.0, 1_800.0, 1_950.0]
    table = s.call("profit_table", [dict(leg) for leg in legs], list(spots))
    for row, spot in zip(table, spots):
        expect.close(row[1], ref_profit(legs, spot), tol=1e-6, what=f"the straddle's profit at {spot}")


@check("A currency forward is a forward", concept="fin.fx_quotes",
       feedback="The van der Merwes sold USD 2,970,000 forward at 16.8970 rand per dollar: a quantity of -2,970,000 dollars, with spot and strike in rand per dollar. The profit comes out in rand.")
def fx_forward(s):
    leg = {"kind": "forward", "strike": 16.8970, "quantity": -2_970_000}
    s.expect_call("leg_profit", dict(leg), 17.40, returns=-2_970_000 * (17.40 - 16.8970), tol=1e-4)
