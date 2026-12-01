def checked_return(start_price, end_price):
    """Simple return as a decimal. Raises ValueError for a start price <= 0 or an end price < 0."""
    if start_price <= 0:
        raise ValueError(f"start price must be positive, got {start_price}")
    if end_price < 0:
        raise ValueError(f"end price cannot be negative, got {end_price}")
    return (end_price - start_price) / start_price


def parse_price(text):
    """Convert vendor price text to a float. Raises ValueError, quoting the text, if it is not a number."""
    cleaned = text.strip().replace(",", "")
    try:
        return float(cleaned)
    except ValueError as error:
        raise ValueError(f"price is not a number: '{text}'") from error


def weekly_returns(feed):
    """Return (returns, rejected) for a list of (ticker, start_text, end_text) rows."""
    returns = {}
    rejected = []
    for ticker, start_text, end_text in feed:
        try:
            start_price = parse_price(start_text)
            end_price = parse_price(end_text)
            returns[ticker] = checked_return(start_price, end_price)
        except ValueError as error:
            rejected.append((ticker, str(error)))
    return returns, rejected


# Try your functions here. Run executes this file; Submit assesses the functions.
feed = [("ALD", "64.10", "66.43"), ("OKG", "0.00", "56.36"), ("BWS", "10.80", "10.59"), ("HLD", "n/a", "46.14")]
returns, rejected = weekly_returns(feed)
for ticker, weekly_return in returns.items():
    print(f"{ticker:<5}{weekly_return:>+8.2%}")
for ticker, reason in rejected:
    print(f"{ticker:<5}rejected: {reason}")
