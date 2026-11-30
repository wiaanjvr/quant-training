def prices_match(first_price, second_price, decimals):
    """True if two prices agree when quoted to `decimals` decimal places."""
    tolerance = 0.5 * 10 ** -decimals
    return abs(first_price - second_price) < tolerance
