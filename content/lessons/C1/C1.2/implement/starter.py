from datetime import date, timedelta

# Settlement cycles in business days. Shares and ETFs settle T+1 in the firm's markets; the Halberd Active
# Equity Fund pays redemptions T+3, as its prospectus says.
CYCLES = {"share": 1, "etf": 1, "fund": 3}


def add_business_days(day, n):
    """The ISO date n business days (Monday to Friday) after day."""
    pass


def settlement_date(trade_date, instrument, cycles):
    """The ISO settlement date of a trade, from the instrument's cycle in cycles."""
    pass


def fill_price(order, bid, ask):
    """The price at which order executes against the quote (bid, ask), or None if it does not."""
    pass


print(settlement_date("2026-11-19", "fund", CYCLES))
print(fill_price({"side": "sell", "type": "stop", "price": 52.00}, 47.80, 47.95))
