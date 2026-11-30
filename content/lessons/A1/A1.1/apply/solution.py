def cagr(start_value, end_value, years):
    """Compound annual growth rate between two values, as a decimal."""
    return (end_value / start_value) ** (1 / years) - 1


def future_value(present_value, annual_rate, years):
    """Value after growing at annual_rate (a decimal) for the given number of years."""
    return present_value * (1 + annual_rate) ** years


# Scratch area: answer Camille's two questions about the Okafor Family Trust.
rate = cagr(4_200_000, 6_930_000, 7)
print("CAGR:", round(rate, 4))
print("Value in five more years:", round(future_value(6_930_000, rate, 5), 2))
