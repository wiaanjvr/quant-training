def clean_isin(raw):
    """A pasted identifier with padding, hyphens and spaces removed, in upper case."""
    return raw.strip().replace("-", "").replace(" ", "").upper()


def masked_account(account_number):
    """The account number with every character except the last four replaced by '*'."""
    hidden_count = len(account_number) - 4
    return "*" * hidden_count + account_number[-4:]
