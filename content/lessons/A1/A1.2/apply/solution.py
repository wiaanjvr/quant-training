def symbol_of(raw_ticker):
    """Cleaned symbol of a custodian ticker: '  hlx.l ' -> 'HLX'."""
    return raw_ticker.strip().upper().partition(".")[0]


def exchange_of(raw_ticker):
    """Cleaned exchange suffix of a custodian ticker: '  hlx.l ' -> 'L', or '' when there is none."""
    return raw_ticker.strip().upper().partition(".")[2]


def note_line(raw_ticker, company, market_value, period_return):
    """One 60-character line of the morning note (see the column table in the brief)."""
    symbol = symbol_of(raw_ticker)
    name = company.strip().title()[:26]
    return f"{symbol:<6} {name:<26} {market_value:>16,.2f} {period_return:>+9.2%}"


# Scratch area: print a few lines and check that the columns line up.
print(note_line("  hlx.l ", "HELIX industrial plc", 1250000.5, 0.0742))
print(note_line("orb.n", "orbis energy", 98400.0, -0.0315))
print(note_line(" kst", "Kestrel Mining", 90000.0, 0.2))
print("-" * 60)
