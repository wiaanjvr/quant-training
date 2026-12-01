# Apply: the nightly valuation.
# The job as it runs today is below. Write nightly_valuation and set HOT_SPOT, to the specification in the
# brief. Leave the legacy functions as they are: they are your reference and your baseline.


def parse_position(line):
    """One line of the custodian's file, "client,ticker,quantity,currency", as a tuple."""
    client, ticker, quantity, currency = line.strip().split(",")
    return client, ticker, float(quantity), currency


def lookup_price(ticker, price_rows):
    """Price of a ticker in its own currency: read down the vendor's rows until it turns up."""
    for listed, price in price_rows:
        if listed == ticker:
            return price
    raise KeyError(ticker)


def latest_rate(currency, rate_rows):
    """Most recent rate from `currency` into pounds: the last row listed for that currency."""
    latest = None
    for day, listed, rate in rate_rows:
        if listed == currency:
            latest = rate
    if latest is None:
        raise KeyError(currency)
    return latest


def nightly_valuation_legacy(position_lines, price_rows, rate_rows):
    """Total value per client in pounds: a dict, with the clients in alphabetical order."""
    totals = {}
    for line in position_lines:
        if not line.strip():
            continue
        client, ticker, quantity, currency = parse_position(line)
        value = quantity * lookup_price(ticker, price_rows) * latest_rate(currency, rate_rows)
        totals[client] = totals.get(client, 0.0) + value
    return dict(sorted(totals.items()))


def sample_night():
    """One night's inputs at about the real size: (position_lines, price_rows, rate_rows)."""
    currencies = ["GBP", "USD", "EUR", "ZAR"]
    rates = {"GBP": 1.0, "USD": 0.79, "EUR": 0.86, "ZAR": 0.043}
    price_rows = [(f"T{number:04d}", 20.0 + (number * 7) % 90 + 0.25) for number in range(6_000)]
    rate_rows = [
        (f"2026-{1 + day // 21:02d}-{1 + day % 21:02d}", currency, rates[currency] * (1 + 0.0004 * ((day * 7 + place) % 11 - 5)))
        for day in range(252)
        for place, currency in enumerate(currencies)
    ]
    position_lines = [
        f"Client {(number * 13) % 300:03d},T{(number * 37) % 6_000:04d},{100 + number % 50},{currencies[(number * 37) % 6_000 % 4]}"
        for number in range(2_000)
    ]
    return position_lines, price_rows, rate_rows
