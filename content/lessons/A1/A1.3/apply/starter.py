def book_summary(holdings):
    """One-line summary: 'Positions: 5 | Total: 1,000,000.00 | Largest: HLX 42.0%'."""
    ...


def top_weight(holdings, count):
    """Combined weight, as a decimal, of the `count` largest positions."""
    ...


def common_holdings(first_book, second_book):
    """Alphabetical list of the tickers held in both books."""
    ...


def with_purchase(holdings, ticker, amount):
    """A new holdings book with `amount` more of `ticker`. The original book is not changed."""
    ...


# Scratch area: Naledi's what-if for the Okafor Family Trust.
okafor = {"HLX": 420_000, "ORB": 310_000, "VEX": 150_000, "KST": 90_000, "MRN": 30_000}
lindqvist = {"KST": 260_000, "TRN": 240_000, "ORB": 180_000, "BRY": 120_000}
