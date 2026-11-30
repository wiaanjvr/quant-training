def book_summary(holdings):
    """One-line summary: 'Positions: 5 | Total: 1,000,000.00 | Largest: HLX 42.0%'."""
    total = sum(holdings.values())
    largest = max(holdings, key=holdings.get)
    weight = holdings[largest] / total
    return f"Positions: {len(holdings)} | Total: {total:,.2f} | Largest: {largest} {weight:.1%}"


def top_weight(holdings, count):
    """Combined weight, as a decimal, of the `count` largest positions."""
    ordered = sorted(holdings.values(), reverse=True)
    return sum(ordered[:count]) / sum(holdings.values())


def common_holdings(first_book, second_book):
    """Alphabetical list of the tickers held in both books."""
    return sorted(set(first_book) & set(second_book))


def with_purchase(holdings, ticker, amount):
    """A new holdings book with `amount` more of `ticker`. The original book is not changed."""
    updated = dict(holdings)
    updated[ticker] = updated.get(ticker, 0) + amount
    return updated


# Scratch area: Naledi's what-if for the Okafor Family Trust.
okafor = {"HLX": 420_000, "ORB": 310_000, "VEX": 150_000, "KST": 90_000, "MRN": 30_000}
lindqvist = {"KST": 260_000, "TRN": 240_000, "ORB": 180_000, "BRY": 120_000}

after = with_purchase(okafor, "TRN", 250_000)
print(book_summary(okafor))
print(book_summary(after))
print("Top three before:", top_weight(okafor, 3), "and after:", top_weight(after, 3))
print("Shared with Lindqvist:", common_holdings(okafor, lindqvist))
print("HLX weight after:", after["HLX"] / sum(after.values()))
