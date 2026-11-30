def clean_ticker(raw):
    """Ticker with surrounding whitespace removed, in upper case."""
    # Replace the line below with your own.
    return raw


def format_amount(amount):
    """Monetary amount as text with thousands separators and two decimals: '1,250,000.50'."""
    return str(amount)


def format_return(decimal_return):
    """Decimal return as a signed percentage with two decimals: '+7.42%'."""
    return str(decimal_return)


# Try your functions here. Run executes this file; Submit assesses the functions.
print(clean_ticker("  hlx.l "))
print(format_amount(1250000.5))
print(format_return(0.0742))
