def position_value(position):
    """Market value of one position, given as a tuple (ticker, shares, cost_price, price)."""
    # Replace the line below with your calculation.
    return 0.0


def position_return(position):
    """Simple return on one position since purchase, as a decimal."""
    return 0.0


def total_value(holdings):
    """Total market value of a holdings book (a dictionary of ticker to market value)."""
    return 0.0


def weight_of(holdings, ticker):
    """Weight of one ticker in the book, as a decimal. 0.0 if the ticker is not held."""
    return 0.0


def unique_sectors(sectors):
    """Alphabetical list of the distinct sector names in a list that may contain repeats."""
    return []


# Try your functions here. Run executes this file; Submit assesses the functions.
book = {"HLX": 420_000, "ORB": 310_000, "VEX": 150_000, "KST": 90_000, "MRN": 30_000}
print(position_value(("HLX", 1_500, 65.0, 84.5)))
print(total_value(book))
print(weight_of(book, "HLX"))
