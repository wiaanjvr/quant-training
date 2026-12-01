import copy
import json

from qcheck import check, expect

with open("carrick_freight.json", encoding="utf-8") as handle:
    CARRICK = json.load(handle)

ZERO = {"borrowings": 0.0, "cash": 0.0, "lease_liabilities": 0.0, "non_controlling_interests": 0.0, "associates": 0.0}
EQUITY = 4200.0 - 1050.0 + 240.0 - 310.0 - 95.0 + 60.0  # 3,045, worked by hand
DILUTED = 124.0 + 9.0 * (1 - 12.0 / 25.0) + 4.0 * (1 - 22.0 / 25.0)  # 129.16: the 31.00 tranche is out


def only(item, amount):
    bridge = dict(ZERO)
    bridge[item] = amount
    return bridge


@check("equity_value: Carrick's equity is ZAR 3,045m", concept="val.ev_bridge",
       feedback="Start from the enterprise value. Borrowings, lease liabilities and non-controlling interests "
       "are claims ahead of the shareholders and come off; cash and associates belong to the shareholders but "
       "were never in FCFF, so they go on.")
def carrick_equity(s):
    actual = s.call("equity_value", CARRICK["enterprise_value"], CARRICK["bridge"])
    expect.close(actual, EQUITY, kind="closed_form", what='equity_value(4200.0, carrick["bridge"])')


@check("equity_value: each bridge item moves the equity in the right direction", concept="val.ev_bridge",
       feedback="Test one item at a time in your head: does a company with more cash have more or less "
       "equity for the same enterprise value? More leases? A larger minority partner? A stake in an associate?")
def each_sign(s):
    for item, sign in [("borrowings", -1), ("cash", 1), ("lease_liabilities", -1),
                       ("non_controlling_interests", -1), ("associates", 1)]:
        actual = s.call("equity_value", 1000.0, only(item, 100.0))
        expect.close(actual, 1000.0 + sign * 100.0, kind="closed_form",
                     what=f'equity_value(1000.0, bridge) with only "{item}" set to 100.0')


@check("diluted_shares: Carrick's options add 5.16m shares at a price of 25.00", concept="val.dilution",
       feedback="Each tranche in the money adds `number * (1 - strike / share_price)` shares: the shares "
       "issued less those the exercise money buys back. A tranche whose strike is above the price adds none.")
def carrick_dilution(s):
    actual = s.call("diluted_shares", CARRICK["shares_in_issue"], CARRICK["options"], CARRICK["share_price"])
    expect.close(actual, DILUTED, kind="closed_form", what='diluted_shares(124.0, carrick["options"], 25.0)')


@check("diluted_shares: options out of the money add nothing", category="edge", concept="val.dilution",
       feedback="Nobody pays more for a share than it is worth, so a tranche struck above the price is not "
       "exercised. Without the condition, `1 - strike / price` is negative for those tranches and they "
       "remove shares, which no option can do.")
def out_of_the_money(s):
    options = [{"number": 2.0, "strike": 40.0}, {"number": 5.0, "strike": 55.0}]
    s.expect_call("diluted_shares", 80.0, options, 30.0, returns=80.0, tol=1e-9)


@check("diluted_shares: an option struck exactly at the price adds nothing", category="edge", concept="val.dilution")
def at_the_money(s):
    s.expect_call("diluted_shares", 80.0, [{"number": 6.0, "strike": 30.0}], 30.0, returns=80.0, tol=1e-9)


@check("diluted_shares: no options means no dilution", category="edge", concept="val.dilution")
def no_options(s):
    s.expect_call("diluted_shares", 80.0, [], 30.0, returns=80.0, tol=1e-9)


@check("diluted_shares: deep in the money, almost every option becomes a share", concept="val.dilution",
       feedback="Exercise brings the company `number * strike` in cash, and the treasury-stock method spends "
       "it buying back shares at the price. Adding the whole number of options ignores that cash.")
def deep(s):
    options = [{"number": 10.0, "strike": 1.0}, {"number": 4.0, "strike": 20.0}]
    expected = 200.0 + 10.0 * (1 - 1.0 / 50.0) + 4.0 * (1 - 20.0 / 50.0)
    s.expect_call("diluted_shares", 200.0, options, 50.0, returns=expected, tol=1e-9)


@check("value_per_share: Carrick is worth about ZAR 23.58 a share, below its price of 25.00",
       concept="val.ev_bridge",
       feedback="Fix `equity_value` and `diluted_shares` first if their checks fail; this one divides the "
       "first by the second. If you got 24.56 you left out the options; 25.06 means the weighted-average "
       "shares, which belong to EPS.")
def carrick_per_share(s):
    c = CARRICK
    actual = s.call("value_per_share", c["enterprise_value"], c["bridge"], c["shares_in_issue"], c["options"], c["share_price"])
    expect.close(actual, EQUITY / DILUTED, kind="closed_form",
                 what='value_per_share(4200.0, carrick["bridge"], 124.0, carrick["options"], 25.0)')


@check("value_per_share works for another company", concept="val.dilution")
def another(s):
    bridge = {"borrowings": 620.0, "cash": 85.0, "lease_liabilities": 44.0, "non_controlling_interests": 0.0,
              "associates": 12.5}
    options = [{"number": 1.5, "strike": 18.0}, {"number": 0.8, "strike": 26.0}]
    equity = 2100.0 - 620.0 + 85.0 - 44.0 - 0.0 + 12.5
    shares = 60.0 + 1.5 * (1 - 18.0 / 24.0)
    actual = s.call("value_per_share", 2100.0, bridge, 60.0, options, 24.0)
    expect.close(actual, equity / shares, kind="closed_form", what="value_per_share(2100.0, bridge, 60.0, options, 24.0)")


@check("The functions do not change the dict or the list they are given", category="quality", concept="val.ev_bridge",
       feedback="Read the values you need; do not pop, delete or overwrite keys in `bridge`, or remove "
       "tranches from `options`. The research note is used again by the next caller.")
def no_mutation(s):
    bridge, options = copy.deepcopy(CARRICK["bridge"]), copy.deepcopy(CARRICK["options"])
    s.expect_no_mutation("equity_value", 4200.0, bridge)
    s.expect_no_mutation("diluted_shares", 124.0, options, 25.0)
    s.expect_no_mutation("value_per_share", 4200.0, bridge, 124.0, options, 25.0)
