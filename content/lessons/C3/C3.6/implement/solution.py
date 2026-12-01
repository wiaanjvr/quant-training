import json


def equity_value(enterprise_value, bridge):
    """Equity value (ZAR m) from the enterprise value and the bridge items in `bridge`.

    Claims ahead of the shareholders (borrowings, leases, minorities) come off; cash and associates,
    which belong to the shareholders but were never in FCFF, go on.
    """
    return (
        enterprise_value
        - bridge["borrowings"]
        + bridge["cash"]
        - bridge["lease_liabilities"]
        - bridge["non_controlling_interests"]
        + bridge["associates"]
    )


def diluted_shares(shares_in_issue, options, share_price):
    """Shares in issue diluted by the in-the-money options, by the treasury-stock method at `share_price`."""
    extra = sum(
        option["number"] * (1 - option["strike"] / share_price)
        for option in options
        if option["strike"] < share_price
    )
    return shares_in_issue + extra


def value_per_share(enterprise_value, bridge, shares_in_issue, options, share_price):
    """Equity value per diluted share, in rand."""
    equity = equity_value(enterprise_value, bridge)
    return equity / diluted_shares(shares_in_issue, options, share_price)


with open("carrick_freight.json", encoding="utf-8") as handle:
    carrick = json.load(handle)

equity = equity_value(carrick["enterprise_value"], carrick["bridge"])
shares = diluted_shares(carrick["shares_in_issue"], carrick["options"], carrick["share_price"])
per_share = value_per_share(
    carrick["enterprise_value"], carrick["bridge"], carrick["shares_in_issue"], carrick["options"], carrick["share_price"]
)
print(f"Equity value ZAR {equity:,.1f}m on {shares:.2f}m diluted shares")
print(f"Value per share ZAR {per_share:.2f} against a price of {carrick['share_price']:.2f}")
