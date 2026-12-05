def liability_durations(payments, rate):
    """(Macaulay, modified) duration in years of payments at the ends of years 1, 2, ..., discounted at rate."""
    present = [amount / (1 + rate) ** year for year, amount in enumerate(payments, start=1)]
    macaulay = sum(year * value for year, value in enumerate(present, start=1)) / sum(present)
    return macaulay, macaulay / (1 + rate)


print(liability_durations([84_000, 88_000, 92_000, 96_000, 64_000, 32_000], 0.036))
