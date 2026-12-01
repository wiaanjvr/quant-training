from qcheck import check, expect

BIDS = [(164.80, 120), (164.65, 150), (164.50, 200), (164.30, 180), (164.10, 250),
        (163.90, 300), (163.60, 220), (163.30, 350), (162.90, 280), (162.40, 400)]
ASKS = [(165.00, 100), (165.15, 160), (165.30, 200), (165.50, 150), (165.70, 260),
        (165.95, 300), (166.20, 240), (166.60, 380), (167.00, 300), (167.50, 420)]


def share_by_share(levels, quantity):
    """Independent route: list every displayed share's price, best first, and average the first ones."""
    prices = [price for price, available in levels for _ in range(available)]
    taken = prices[:quantity]
    return (len(taken), sum(taken) / len(taken)) if taken else (0, None)


def compare_walk(s, levels, quantity, label):
    result = s.call("walk_book", [tuple(l) for l in levels], quantity)
    expect.true(isinstance(result, tuple) and len(result) == 2, f"`{label}` should return a tuple (filled, average_price).")
    filled, average = share_by_share(levels, quantity)
    expect.equal(result[0], filled, what=f"{label}[0], the shares filled")
    if average is None:
        expect.equal(result[1], None, what=f"{label}[1]")
    else:
        expect.close(result[1], average, kind="closed_form", what=f"{label}[1], the average price")


@check("Kestrel's mid and spread", concept="fin.bid_ask_spread",
       feedback="The mid is halfway between the best bid and the best ask; the spread in bps is (ask - bid) / mid x 10,000.")
def kestrel(s):
    result = s.call("mid_and_spread", list(BIDS), list(ASKS))
    expect.true(isinstance(result, tuple) and len(result) == 2, "`mid_and_spread(bids, asks)` should return a tuple (mid, spread_bps).")
    expect.close(result[0], (164.80 + 165.00) / 2, kind="closed_form", what="mid_and_spread(bids, asks)[0]")
    expect.close(result[1], 0.20 / 164.90 * 10_000, rel=1e-9, what="mid_and_spread(bids, asks)[1]")


@check("Another book: the spread is measured against its own mid", concept="fin.bid_ask_spread",
       feedback="Use the first level of each side, which is the best, and divide by the mid, not by the bid or the ask.")
def tarn(s):
    result = s.call("mid_and_spread", [(8.84, 9000), (8.83, 14000)], [(8.86, 6000), (8.87, 9000)])
    expect.true(isinstance(result, tuple) and len(result) == 2, "`mid_and_spread(...)` should return a tuple (mid, spread_bps).")
    expect.close(result[0], 8.85, kind="closed_form", what="mid_and_spread(tarn_bids, tarn_asks)[0]")
    expect.close(result[1], 0.02 / 8.85 * 10_000, rel=1e-9, what="mid_and_spread(tarn_bids, tarn_asks)[1]")


@check("The spread in ticks is a whole number, rounded not truncated", concept="py.float_precision",
       feedback="(165.00 - 164.80) / 0.01 is 19.999999999998863 in binary. int() truncates it to 19; round() gives the true count.")
def ticks(s):
    result = s.call("spread_in_ticks", 164.80, 165.00, 0.01)
    expect.true(isinstance(result, int) and not isinstance(result, bool), f"`spread_in_ticks(164.80, 165.00, 0.01)` should return an int, but it returned {result!r}.")
    expect.equal(result, 20, what="spread_in_ticks(164.80, 165.00, 0.01)")


@check("Ticks for other prices and tick sizes", category="edge", concept="py.float_precision",
       feedback="Whatever the tick, the count must come out whole and right, including when the float lands just below it.")
def other_ticks(s):
    for bid, ask, tick, expected in [(8.84, 8.86, 0.01, 2), (99.85, 100.05, 0.05, 4), (0.0995, 0.1005, 0.0005, 2), (17.67, 17.68, 0.01, 1)]:
        s.expect_call("spread_in_ticks", bid, ask, tick, returns=expected)


@check("A larger sale walks several levels", concept="fin.order_book",
       feedback="Take all of each level until the last, which is taken only in part, and weight each price by the shares taken there.")
def several(s):
    compare_walk(s, BIDS, 100, "walk_book(bids, 100)")
    compare_walk(s, BIDS, 500, "walk_book(bids, 500)")
    compare_walk(s, BIDS, 470, "walk_book(bids, 470)")


@check("The same walk buys up the asks", concept="fin.order_book")
def buys(s):
    compare_walk(s, ASKS, 1_234, "walk_book(asks, 1234)")


@check("An order larger than the book fills only what is displayed", category="edge", concept="fin.order_book",
       feedback="When the levels run out, stop: filled is the whole book, and the average covers only what was filled.")
def too_big(s):
    compare_walk(s, BIDS, 39_700, "walk_book(bids, 39700)")


@check("Nothing filled returns (0, None)", category="edge", concept="py.accumulators",
       feedback="With nothing filled there is no average price. Dividing by zero filled shares raises an error, and 0.0 would claim a price of zero.")
def empty(s):
    s.expect_call("walk_book", list(BIDS), 0, returns=(0, None))
    s.expect_call("walk_book", [], 500, returns=(0, None))


@check("The book is not changed", category="quality", concept="py.loops")
def no_mutation(s):
    s.expect_no_mutation("walk_book", [list(l) for l in BIDS], 900)


@check("Hidden check", hidden=True, concept="fin.order_book",
       feedback="Another book with uneven levels: every level's price must be weighted by the shares actually taken there, including the part-taken last level.")
def hidden(s):
    levels = [(20.02, 35), (20.05, 410), (20.09, 5), (20.20, 1_000)]
    compare_walk(s, levels, 451, "walk_book on another book")
