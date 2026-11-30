def clean_ticker(raw):
    """Ticker with surrounding whitespace removed, in upper case."""
    return raw.strip().upper()


def format_amount(amount):
    """Monetary amount as text with thousands separators and two decimals: '1,250,000.50'."""
    return f"{amount:,.2f}"


def format_return(decimal_return):
    """Decimal return as a signed percentage with two decimals: '+7.42%'."""
    return f"{decimal_return:+.2%}"
