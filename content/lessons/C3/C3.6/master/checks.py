import copy
import json

from qcheck import check, expect

with open("tregarron.json", encoding="utf-8") as handle:
    TREGARRON = json.load(handle)

RESEARCH = TREGARRON["valuations"]["research"]
BROKER = TREGARRON["valuations"]["broker"]
OPTIONS = TREGARRON["options"]


def consistent(equity, shares, options):
    """Independent reference: try every subset of tranches and keep the one that is self-consistent."""
    from itertools import combinations

    if equity <= 0:
        return 0.0
    tranches = [(o["number"], o["strike"]) for o in options]
    found = []
    for size in range(len(tranches) + 1):
        for subset in combinations(range(len(tranches)), size):
            value = (equity + sum(tranches[i][0] * tranches[i][1] for i in subset)) / (shares + sum(tranches[i][0] for i in subset))
            if all((tranches[i][1] < value) == (i in subset) for i in range(len(tranches))):
                found.append(value)
    assert len(found) == 1, found
    return found[0]


def bridge(**changes):
    base = {"borrowings": 0.0, "cash": 0.0, "lease_liabilities": 0.0, "leases_in_fcff": False,
            "non_controlling_interests": 0.0, "associates": 0.0}
    base.update(changes)
    return base


@check("Research's valuation: about ZAR 22.61 a share, with two tranches exercised", concept="val.dilution",
       feedback="Equity is 4,130m here. Exercise the tranches whose strike is below the value you are "
       "returning, not below the market price: at research's value the tranche at 21.00 is in the money, and "
       "the one at 26.00 is not.")
def research(s):
    actual = s.call("per_share_value", RESEARCH["enterprise_value"], RESEARCH["bridge"], 180.0, OPTIONS)
    expect.close(actual, consistent(4130.0, 180.0, OPTIONS), kind="closed_form",
                 what='per_share_value(5600.0, research["bridge"], 180.0, options)')


@check("The broker's valuation: leases already paid inside FCFF are not subtracted again", concept="val.non_operating",
       feedback="When `leases_in_fcff` is True the cash flows have already paid for the leases, so the lease "
       "liability is not a claim to subtract. When it is False, it is.")
def broker(s):
    actual = s.call("per_share_value", BROKER["enterprise_value"], BROKER["bridge"], 180.0, OPTIONS)
    expect.close(actual, consistent(4200.0, 180.0, OPTIONS), kind="closed_form",
                 what='per_share_value(5150.0, broker["bridge"], 180.0, options)')


@check("Every bridge item moves the value in the right direction", concept="val.ev_bridge",
       feedback="Borrowings, leases (when FCFF is before lease payments) and non-controlling interests are "
       "claims ahead of the shareholders. Cash and associates belong to them but were never in FCFF.")
def signs(s):
    for item, sign in [("borrowings", -1), ("cash", 1), ("lease_liabilities", -1), ("non_controlling_interests", -1), ("associates", 1)]:
        actual = s.call("per_share_value", 1000.0, bridge(**{item: 100.0}), 100.0, [])
        expect.close(actual, (1000.0 + sign * 100.0) / 100.0, kind="closed_form",
                     what=f'per_share_value(1000.0, bridge with only "{item}" = 100.0, 100.0, [])')


@check("No tranche in the money: the value is equity over shares in issue", category="edge", concept="val.dilution")
def none_in_the_money(s):
    options = [{"number": 3.0, "strike": 40.0}, {"number": 2.0, "strike": 55.0}]
    s.expect_call("per_share_value", 3000.0, bridge(borrowings=500.0, cash=100.0), 100.0, options, returns=26.0, tol=1e-9)


@check("Claims larger than the business leave the shares worth 0.0", category="edge", concept="val.ev_bridge",
       feedback="Limited liability: shareholders can lose what they paid, not more. When equity is zero or "
       "negative, return 0.0, and do not let options be exercised into a company with no equity.")
def underwater(s):
    options = [{"number": 5.0, "strike": 1.0}]
    s.expect_call("per_share_value", 800.0, bridge(borrowings=900.0, cash=20.0), 50.0, options, returns=0.0, tol=1e-12)
    s.expect_call("per_share_value", 880.0, bridge(borrowings=900.0, cash=20.0), 50.0, options, returns=0.0, tol=1e-12)


@check("The arguments are not modified", category="quality", concept="val.dilution",
       feedback="Sort a copy (`sorted(options, key=...)`) rather than the caller's list (`options.sort(...)`), "
       "and read the bridge without changing it.")
def no_mutation(s):
    options = list(reversed(copy.deepcopy(OPTIONS)))
    s.expect_no_mutation("per_share_value", 5600.0, copy.deepcopy(RESEARCH["bridge"]), 180.0, options)


@check("Hidden check", hidden=True, concept="val.dilution",
       feedback="A hidden case lists the tranches in no particular order, with the cheapest last. Decide which "
       "tranches are exercised by their strikes, not by their position in the list.")
def unsorted(s):
    options = [{"number": 4.0, "strike": 26.0}, {"number": 5.0, "strike": 21.0}, {"number": 2.5, "strike": 9.5},
               {"number": 6.0, "strike": 14.0}]
    actual = s.call("per_share_value", 5900.0, bridge(borrowings=1200.0, cash=250.0, lease_liabilities=400.0), 170.0, options)
    expect.close(actual, consistent(5900.0 - 1200.0 + 250.0 - 400.0, 170.0, options), kind="closed_form", what="the value per share")


@check("Hidden check", hidden=True, category="edge", concept="val.dilution",
       feedback="A hidden case has a very large tranche with a very low strike. Exercising it drags the value per "
       "share below the strike of a smaller tranche that looked in the money at first. Your answer must be "
       "self-consistent: exactly the tranches struck below the value you return are exercised.")
def dragged_down(s):
    options = [{"number": 1.0, "strike": 9.9}, {"number": 1000.0, "strike": 1.0}]
    actual = s.call("per_share_value", 1000.0, bridge(), 100.0, options)
    expect.close(actual, consistent(1000.0, 100.0, options), kind="closed_form", what="the value per share")


@check("Hidden check", hidden=True, category="numerical", concept="val.dilution",
       feedback="Your value per share and the options you exercise at it must satisfy the treasury-stock "
       "identity: value times (shares + dilution at that value) equals the equity value. Check other "
       "companies, other strikes, and minorities and associates as well as leases.")
def identity(s):
    cases = [
        (2400.0, bridge(borrowings=300.0, cash=80.0, lease_liabilities=150.0, leases_in_fcff=True,
                        non_controlling_interests=45.0, associates=60.0), 90.0,
         [{"number": 2.0, "strike": 18.0}, {"number": 3.0, "strike": 24.0}, {"number": 1.5, "strike": 23.0}]),
        (760.0, bridge(borrowings=120.0, cash=15.0, non_controlling_interests=12.0), 40.0,
         [{"number": 0.4, "strike": 15.9}, {"number": 0.2, "strike": 16.1}]),
    ]
    for ev, items, shares, options in cases:
        leases = 0.0 if items["leases_in_fcff"] else items["lease_liabilities"]
        equity = ev - items["borrowings"] + items["cash"] - leases - items["non_controlling_interests"] + items["associates"]
        actual = s.call("per_share_value", ev, items, shares, options)
        expect.close(actual, consistent(equity, shares, options), kind="closed_form", what="the value per share")
        diluted = shares + sum(o["number"] * (1 - o["strike"] / actual) for o in options if o["strike"] < actual)
        expect.close(actual * diluted, equity, rel=1e-9, what="value per share times diluted shares")
