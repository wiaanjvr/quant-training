import json


def equity_value(enterprise_value, bridge):
    """Equity value (millions), counting leases only when FCFF is before lease payments."""
    leases = 0.0 if bridge["leases_in_fcff"] else bridge["lease_liabilities"]
    return (
        enterprise_value
        - bridge["borrowings"]
        + bridge["cash"]
        - leases
        - bridge["non_controlling_interests"]
        + bridge["associates"]
    )


def per_share_value(enterprise_value, bridge, shares_in_issue, options):
    """Value per share with options exercised at that value: exactly the tranches struck below it.

    Exercising a tranche brings in number * strike of cash and issues number shares, which moves the value
    towards the strike but never below it. So the tranches are taken cheapest first, stopping at the first
    one that is not in the money. Shareholders cannot lose more than their shares: no equity, no value.
    """
    equity = equity_value(enterprise_value, bridge)
    if equity <= 0:
        return 0.0
    cash_received = 0.0
    new_shares = 0.0
    value = equity / shares_in_issue
    for option in sorted(options, key=lambda o: o["strike"]):
        if option["strike"] >= value:
            break
        cash_received += option["number"] * option["strike"]
        new_shares += option["number"]
        value = (equity + cash_received) / (shares_in_issue + new_shares)
    return value


with open("tregarron.json", encoding="utf-8") as handle:
    tregarron = json.load(handle)

for name, valuation in tregarron["valuations"].items():
    value = per_share_value(valuation["enterprise_value"], valuation["bridge"], tregarron["shares_in_issue"], tregarron["options"])
    print(f"{name:>8}: ZAR {value:.2f} a share against a market price of {tregarron['market_price']:.2f}")
