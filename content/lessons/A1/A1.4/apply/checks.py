from qcheck import check, expect


@check("max_drawdown: 100, 120, 90, 110 has fallen 25% from its peak", concept="fin.drawdown")
def drawdown_basic(s):
    s.expect_call("max_drawdown", [100.0, 120.0, 90.0, 110.0], returns=-0.25, tol=1e-12)


@check(
    "max_drawdown: a fall is measured from the highest price so far",
    concept="fin.drawdown",
    feedback="Measure each price against the highest price seen up to that point, not against the "
    "highest price in the whole series. An investor in month two could not have known about a peak "
    "in month three.",
)
def drawdown_running_peak(s):
    s.expect_call("max_drawdown", [100.0, 80.0, 120.0, 110.0], returns=-0.20, tol=1e-12)


@check("max_drawdown: no fall, or too few prices, gives 0.0", category="edge", concept="fin.drawdown")
def drawdown_nothing_to_measure(s):
    s.expect_call("max_drawdown", [50.0, 55.0, 55.0, 61.0], returns=0.0)
    s.expect_call("max_drawdown", [42.0], returns=0.0)
    s.expect_call("max_drawdown", [], returns=0.0)


@check("position_weights: each value divided by the total", concept="fin.portfolio_weights")
def weights_basic(s):
    weights = s.call("position_weights", {"HLX": 300_000.0, "ORB": 500_000.0, "VHG": 200_000.0})
    expect.is_type(weights, dict, what="position_weights(holdings)")
    expect.equal(sorted(weights), ["HLX", "ORB", "VHG"], what="sorted(position_weights(holdings))")
    for ticker, expected in [("HLX", 0.3), ("ORB", 0.5), ("VHG", 0.2)]:
        expect.close(weights[ticker], expected, tol=1e-12, what=f'position_weights(holdings)["{ticker}"]')


@check("position_weights: the weights sum to one", category="numerical", concept="fin.portfolio_weights")
def weights_sum(s):
    holdings = {"HLX": 1_840_000.0, "ORB": 3_105_000.0, "VHG": 920_000.0, "KDR": 2_300_000.0, "TMS": 417_250.5}
    weights = s.call("position_weights", holdings)
    expect.is_type(weights, dict, what="position_weights(holdings)")
    total = 0.0
    for weight in weights.values():
        total += weight
    expect.close(total, 1.0, tol=1e-9, what="sum(position_weights(holdings).values())")


@check(
    "position_weights leaves the holdings it was given unchanged",
    category="quality",
    concept="py.dicts",
    feedback="Build the weights in a new, empty dict. Writing them back into `holdings` destroys the "
    "market values that the caller still needs.",
)
def weights_no_mutation(s):
    s.expect_no_mutation("position_weights", {"HLX": 300_000.0, "ORB": 500_000.0})


@check("largest_position: the ticker with the highest market value", concept="py.accumulators")
def largest_basic(s):
    s.expect_call("largest_position", {"HLX": 1_840_000.0, "ORB": 3_105_000.0, "VHG": 920_000.0}, returns="ORB")


@check(
    "largest_position: a tie goes to the first, one holding is the largest, none gives None",
    category="edge",
    concept="py.accumulators",
    feedback="Start with no best position at all (None), and replace it only when a value is strictly "
    "greater than the best so far. That one rule handles the empty portfolio, the single holding and the tie.",
)
def largest_edges(s):
    s.expect_call("largest_position", {"KDR": 500_000.0, "TMS": 750_000.0, "ORB": 750_000.0}, returns="TMS")
    s.expect_call("largest_position", {"VHG": 920_000.0}, returns="VHG")
    s.expect_call("largest_position", {}, returns=None)


@check(
    "max_drawdown makes a single pass through a long price history",
    category="efficiency",
    concept="py.accumulators",
    feedback="Carry the highest price so far forward in a variable. Recomputing it from the start of the "
    "list at every step makes the work grow with the square of the number of prices.",
)
def drawdown_single_pass(s):
    prices = []
    price = 100.0
    for day in range(20_000):
        if day % 7 == 0:
            price = price * 0.997
        else:
            price = price * 1.0004
        prices.append(price)
    elapsed = s.seconds("max_drawdown", prices, repeat=1)
    expect.true(
        elapsed < 0.15,
        f"`max_drawdown` took {elapsed:.2f} seconds on 20,000 prices. A single pass takes a few thousandths.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.drawdown",
    feedback="A hidden case has its worst fall after a second, higher peak, and contains prices that "
    "repeat. The running peak has to keep updating for the whole series, and a price equal to the peak "
    "is not a fall.",
)
def drawdown_hidden(s):
    s.expect_call("max_drawdown", [100.0, 90.0, 130.0, 130.0, 78.0, 104.0], returns=-0.40, tol=1e-12)
    s.expect_call("max_drawdown", [10.0, 10.0, 10.0], returns=0.0)
    s.expect_call("max_drawdown", [200.0, 150.0], returns=-0.25, tol=1e-12)
