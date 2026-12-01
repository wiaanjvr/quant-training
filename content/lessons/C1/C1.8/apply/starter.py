import csv


def load_curves(path):
    """date -> {expiry: price}."""
    pass


def load_spot(path, commodity):
    """date -> price for one commodity."""
    pass


def roll_fund(curves, nav_start):
    """[(date, nav)] on every roll date, holding the next expiry after each roll."""
    pass


def oil_report(curves, spot, nav_start=25.0):
    """Spot and fund returns, the contango at each roll, the roll cost and the letter's line."""
    pass


curves = load_curves("brent_futures.csv")
spot = load_spot("commodities.csv", "brent")
print(oil_report(curves, spot))
