import json


def equity_value(enterprise_value, bridge):
    """Equity value (ZAR m) from the enterprise value and the bridge items in `bridge`."""
    ...


def diluted_shares(shares_in_issue, options, share_price):
    """Shares in issue diluted by the in-the-money options, by the treasury-stock method at `share_price`."""
    ...


def value_per_share(enterprise_value, bridge, shares_in_issue, options, share_price):
    """Equity value per diluted share, in rand."""
    ...


with open("carrick_freight.json", encoding="utf-8") as handle:
    carrick = json.load(handle)

print(carrick["bridge"])
