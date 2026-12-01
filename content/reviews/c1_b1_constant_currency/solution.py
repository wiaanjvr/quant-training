holdings = {"EUR": (4_000_000, 4_080_000), "USD": (2_500_000, 2_475_000), "GBP": (600_000, 618_000)}
rates_start = {"EUR": 1.036074, "GBP": 1.202567}   # 28 February 2025
rates_end = {"EUR": 1.120523, "GBP": 1.240297}     # 27 February 2026


def currency_split(holdings, rates_start, rates_end, base):
    """(total, constant, effect): the return in base, at constant rates, and the currency effect."""
    price = lambda rates, code: rates.get(code, 1.0) / rates.get(base, 1.0)
    start = sum(v0 * price(rates_start, c) for c, (v0, _) in holdings.items())
    end = sum(v1 * price(rates_end, c) for c, (_, v1) in holdings.items())
    constant_end = sum(v1 * price(rates_start, c) for c, (_, v1) in holdings.items())
    total, constant = end / start - 1, constant_end / start - 1
    return total, constant, (1 + total) / (1 + constant) - 1


print(currency_split(holdings, rates_start, rates_end, "EUR"))
