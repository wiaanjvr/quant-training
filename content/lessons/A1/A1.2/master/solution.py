def parse_amount(text):
    """Number in a custodian amount such as 'USD 1,250,000.50', as a float."""
    return float(text.strip()[3:].replace(",", ""))


def restate_amount(text):
    """Custodian amount in house style: 'USD 1,250,000.50'."""
    currency = text.strip()[:3].upper()
    return f"{currency} {parse_amount(text):,.2f}"


def parse_return(text):
    """Decimal return for a percentage shown as text: '+7.42%' -> 0.0742."""
    return float(text.strip().strip("%")) / 100


def mask_account(account_number):
    """Account number with spaces removed and all but its last four characters masked."""
    compact = account_number.replace(" ", "")
    return "*" * (len(compact) - 4) + compact[-4:]
