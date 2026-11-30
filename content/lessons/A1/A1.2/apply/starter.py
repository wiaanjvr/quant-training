def symbol_of(raw_ticker):
    """Cleaned symbol of a custodian ticker: '  hlx.l ' -> 'HLX'."""
    ...


def exchange_of(raw_ticker):
    """Cleaned exchange suffix of a custodian ticker: '  hlx.l ' -> 'L', or '' when there is none."""
    ...


def note_line(raw_ticker, company, market_value, period_return):
    """One 60-character line of the morning note (see the column table in the brief)."""
    ...


# Scratch area: print a few lines and check that the columns line up.
