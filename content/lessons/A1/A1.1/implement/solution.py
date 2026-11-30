def simple_return(start_price, end_price):
    """Simple return between two prices, as a decimal (0.10 means 10%)."""
    return (end_price - start_price) / start_price


def total_return(start_price, end_price, income):
    """Total return including income received over the period, as a decimal."""
    return (end_price + income - start_price) / start_price
