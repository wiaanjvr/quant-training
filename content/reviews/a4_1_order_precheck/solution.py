"""Naledi's pre-trade check: may this order go to the broker?"""

MAX_UNAPPROVED_VALUE = 250_000  # US dollars: a larger order needs a portfolio manager's approval


def may_send(order: dict, restricted: set[str]) -> bool:
    """True if the order has a real quantity, is not restricted, and is small enough or approved."""
    if order["quantity"] <= 0:
        return False
    if order["ticker"] in restricted:
        return False
    if order["quantity"] * order["price"] <= MAX_UNAPPROVED_VALUE:
        return True
    return order["approved"]


ORDER = {"ticker": "NGB", "quantity": 900, "price": 202.85, "approved": False}
print(may_send(ORDER, {"HLD", "KSC"}))
