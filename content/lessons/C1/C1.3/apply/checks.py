import math

import pandas as pd

from qcheck import check, expect

HOLDING = 39_700
VOL = 0.022


def reference_book(path):
    frame = pd.read_csv(path)
    bids = frame[frame["side"] == "BID"].sort_values("price", ascending=False)
    asks = frame[frame["side"] == "ASK"].sort_values("price")
    return list(zip(bids["price"], bids["quantity"])), list(zip(asks["price"], asks["quantity"]))


def reference_adv(ticker, end, days):
    prices = pd.read_csv("prices.csv")
    rows = prices[(prices["ticker"] == ticker) & (prices["date"] <= end)].sort_values("date")
    return float(rows["volume"].tail(days).mean())


def reference_estimate(bids, asks, quantity, adv, vol, coefficient=1.0, cap=0.2):
    """Share by share for the book; the model straight from its formula."""
    mid = (bids[0][0] + asks[0][0]) / 2
    prices = [p for p, q in bids for _ in range(int(q))][:quantity]
    average = sum(prices) / len(prices)
    cost = coefficient * vol * (quantity / adv) ** 0.5 * 10_000
    return {
        "mid": mid, "book_filled": len(prices), "book_average": average,
        "book_shortfall_bps": (mid - average) / mid * 10_000, "participation": quantity / adv,
        "model_cost_bps": cost, "model_proceeds": quantity * mid * (1 - cost / 10_000),
        "days_needed": math.ceil(quantity / (cap * adv)),
    }


def player_book(s, path="kestrel_book.csv"):
    result = s.call("load_book", path)
    expect.true(isinstance(result, tuple) and len(result) == 2, "`load_book(...)` should return a tuple (bids, asks).")
    return [tuple(l) for l in result[0]], [tuple(l) for l in result[1]]


def compare_estimate(actual, expected, what):
    expect.true(isinstance(actual, dict), f"`{what}` should return a dict.")
    expect.equal(sorted(actual), sorted(expected), what=f"the keys of {what}")
    expect.equal(actual["book_filled"], expected["book_filled"], what=f"{what}['book_filled']")
    expect.equal(actual["days_needed"], expected["days_needed"], what=f"{what}['days_needed']")
    for key in ["mid", "book_average", "book_shortfall_bps", "participation", "model_cost_bps"]:
        expect.close(actual[key], expected[key], kind="closed_form", what=f"{what}['{key}']")
    expect.close(actual["model_proceeds"], expected["model_proceeds"], kind="money", what=f"{what}['model_proceeds']")


@check("The book loads best level first on each side", concept="py.sorting_keys",
       feedback="Convert each price with float() and each quantity with int(), then sort: bids by price from the highest, asks by price from the lowest.")
def loads(s):
    bids, asks = player_book(s)
    expected_bids, expected_asks = reference_book("kestrel_book.csv")
    expect.equal(len(bids), 10, what="len(bids)")
    expect.seq_close([p for p, _ in bids], [p for p, _ in expected_bids], tol=1e-12, what="the bid prices, in order")
    expect.seq_close([p for p, _ in asks], [p for p, _ in expected_asks], tol=1e-12, what="the ask prices, in order")
    expect.is_type(bids[0][1], int, what="bids[0][1], a quantity")
    expect.equal([q for _, q in bids], [int(q) for _, q in expected_bids], what="the bid quantities, in order")


@check("Kestrel's average daily volume over 20 days", concept="fin.liquidity",
       feedback="Keep only KSC rows dated on or before the end date, in date order, and average the last 20 volumes.")
def adv(s):
    value = s.call("average_daily_volume", "prices.csv", "KSC", "2026-10-30")
    expect.close(value, reference_adv("KSC", "2026-10-30", 20), kind="closed_form", what="average_daily_volume('prices.csv', 'KSC', '2026-10-30')")


@check("Another ticker, end date and window", category="edge", concept="py.accumulators",
       feedback="The ticker, the end date and the number of days are all parameters. Rows after the end date must not count.")
def adv_other(s):
    value = s.call("average_daily_volume", "prices.csv", "TRS", "2026-06-30", days=60)
    expect.close(value, reference_adv("TRS", "2026-06-30", 60), kind="closed_form", what="average_daily_volume('prices.csv', 'TRS', '2026-06-30', days=60)")


def nakamura(s):
    bids, asks = player_book(s)
    adv = reference_adv("KSC", "2026-10-30", 20)
    actual = s.call("sale_estimate", bids, asks, HOLDING, adv, VOL)
    expect.true(isinstance(actual, dict), "`sale_estimate(...)` should return a dict.")
    return actual, reference_estimate(*reference_book("kestrel_book.csv"), HOLDING, adv, VOL)


@check("The visible book takes 2,450 shares, 77.8 bps below the mid", concept="fin.order_book",
       feedback="Walk the sorted bids with the whole holding: the book runs out, and the average covers only what was filled.")
def book_part(s):
    actual, expected = nakamura(s)
    expect.close(actual["mid"], expected["mid"], kind="closed_form", what="sale_estimate(...)['mid']")
    expect.equal(actual["book_filled"], 2_450, what="sale_estimate(...)['book_filled']")
    expect.close(actual["book_average"], expected["book_average"], kind="closed_form", what="sale_estimate(...)['book_average']")
    expect.close(actual["book_shortfall_bps"], expected["book_shortfall_bps"], kind="closed_form", what="sale_estimate(...)['book_shortfall_bps']")


@check("Participation in a day's volume", concept="fin.liquidity",
       feedback="Participation is the order's size over average daily volume: about 9, nine days of the whole market's trading.")
def participation(s):
    actual, expected = nakamura(s)
    expect.close(actual["participation"], expected["participation"], kind="closed_form", what="sale_estimate(...)['participation']")


@check("The square-root model's cost and proceeds", concept="fin.trading_costs",
       feedback="Cost in bps is coefficient x daily volatility x the square root of (quantity / ADV) x 10,000; proceeds are the holding at the mid less that cost.")
def model(s):
    actual, expected = nakamura(s)
    expect.close(actual["model_cost_bps"], expected["model_cost_bps"], kind="closed_form", what="sale_estimate(...)['model_cost_bps']")
    expect.close(actual["model_proceeds"], expected["model_proceeds"], kind="money", what="sale_estimate(...)['model_proceeds']")


@check("Days needed at 20% of volume, rounded up", category="edge", concept="fin.liquidity",
       feedback="45.2 days of trading is 46 days: a partial day is still a day, so round up with math.ceil, and return an int.")
def days(s):
    actual, _ = nakamura(s)
    expect.true(isinstance(actual["days_needed"], int) and not isinstance(actual["days_needed"], bool), f"`sale_estimate(...)['days_needed']` should be an int, but it is {actual['days_needed']!r}.")
    expect.equal(actual["days_needed"], 46, what="sale_estimate(...)['days_needed']")


@check("The coefficient and the cap are parameters", category="edge", concept="fin.trading_costs",
       feedback="Use the coefficient and the participation cap you are given; neither is fixed.")
def parameters(s):
    bids, asks = player_book(s)
    adv = reference_adv("KSC", "2026-10-30", 20)
    actual = s.call("sale_estimate", bids, asks, HOLDING, adv, VOL, coefficient=0.6, max_participation=0.1)
    compare_estimate(actual, reference_estimate(*reference_book("kestrel_book.csv"), HOLDING, adv, VOL, 0.6, 0.1), "sale_estimate(..., coefficient=0.6, max_participation=0.1)")


OTHER_BOOK = """side,price,quantity
BID,99.85,120
ASK,100.20,160
BID,100.05,40
ASK,100.45,90
BID,99.40,200
ASK,100.10,75
BID,99.70,150
"""


@check("Hidden check", hidden=True, concept="py.sorting_keys",
       feedback="Another book whose prices run either side of 100. Sorted as text, '100.50' comes before '99.50' in ascending order, because text compares character by character. Convert prices to numbers before sorting.")
def hidden_sort(s):
    with open("other_book.csv", "w", encoding="utf-8") as handle:
        handle.write(OTHER_BOOK)
    bids, asks = player_book(s, "other_book.csv")
    expected_bids, expected_asks = reference_book("other_book.csv")
    expect.seq_close([p for p, _ in bids], [p for p, _ in expected_bids], tol=1e-12, what="the bid prices of another book")
    expect.seq_close([p for p, _ in asks], [p for p, _ in expected_asks], tol=1e-12, what="the ask prices of another book")


@check("Hidden check", hidden=True, category="edge", concept="fin.liquidity",
       feedback="A smaller order that the visible book can absorb in full: every share is filled, and the days needed still round up.")
def hidden_small(s):
    bids, asks = player_book(s)
    adv = reference_adv("KSC", "2026-10-30", 20)
    actual = s.call("sale_estimate", bids, asks, 1_000, adv, VOL)
    compare_estimate(actual, reference_estimate(*reference_book("kestrel_book.csv"), 1_000, adv, VOL), "sale_estimate for 1,000 shares")
