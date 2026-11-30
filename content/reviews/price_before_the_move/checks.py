from qcheck import check, expect

BASE = (
    "A return is measured against the starting price. Adding the percentage back on to the ending "
    "price takes it of the wrong base."
)


@check("price_after: 100 after +10% is 110", concept="fin.simple_return")
def after_gain(s):
    s.expect_call("price_after", 100.0, 0.10, returns=110.0)


@check("price_before: 110 after +10% started at 100", concept="fin.simple_return", feedback=BASE)
def before_gain(s):
    s.expect_call("price_before", 110.0, 0.10, returns=100.0)


@check("price_before: 54.60 after -9% started at 60", concept="fin.simple_return", feedback=BASE)
def before_loss(s):
    s.expect_call("price_before", 54.60, -0.09, returns=60.0)


@check("A return of zero leaves the price unchanged", category="edge", concept="fin.simple_return")
def no_move(s):
    s.expect_call("price_before", 42.5, 0.0, returns=42.5)
    s.expect_call("price_after", 42.5, 0.0, returns=42.5)


@check(
    "price_before undoes price_after",
    category="numerical",
    concept="fin.simple_return",
    feedback="The two functions are inverses: applying a return and then asking for the price before it "
    "must give back the price you started with. " + BASE,
)
def round_trip(s):
    for start, move in [(84.2, -0.037), (12.5, 0.6), (300.0, -0.5)]:
        end = s.call("price_after", start, move)
        back = s.call("price_before", end, move)
        expect.close(back, start, rel=1e-9, what=f"price_before(price_after({start}, {move}), {move})")
