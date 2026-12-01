holdings = {"EUR": (4_000_000, 4_080_000), "USD": (2_500_000, 2_475_000), "GBP": (600_000, 618_000)}
rates_start = {"EUR": 1.036074, "GBP": 1.202567}   # 28 February 2025
rates_end = {"EUR": 1.120523, "GBP": 1.240297}     # 27 February 2026


def currency_split(holdings, rates_start, rates_end, base):
    """(total, constant, effect): the return in base, at constant rates, and the currency effect."""
    pass


print(currency_split(holdings, rates_start, rates_end, "EUR"))
