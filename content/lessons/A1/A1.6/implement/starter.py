def checked_return(start_price, end_price):
    """Simple return as a decimal. Raises ValueError for a start price <= 0 or an end price < 0."""
    # Add the two guard clauses here, before the calculation.
    return (end_price - start_price) / start_price


def parse_price(text):
    """Convert vendor price text to a float. Raises ValueError, quoting the text, if it is not a number."""
    # Clean the text, then convert it inside a try. Replace float()'s error with a better one.
    return float(text)


def weekly_returns(feed):
    """Return (returns, rejected) for a list of (ticker, start_text, end_text) rows."""
    returns = {}
    rejected = []
    for ticker, start_text, end_text in feed:
        # Parse both prices and compute the return. If a ValueError is raised on the way,
        # record (ticker, reason) in `rejected` and carry on with the next row.
        ...
    return returns, rejected


# Try your functions here. Run executes this file; Submit assesses the functions.
print(parse_price(" 66.43 "))
print(weekly_returns([("ALD", "64.10", "66.43"), ("OKG", "0.00", "56.36"), ("BWS", "10.80", "10.59")]))
