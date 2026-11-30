def fee_drag(initial_value, gross_return, annual_fee, years):
    """Ending value at the gross return minus ending value at the return net of the fee."""
    gross_value = initial_value * (1 + gross_return) ** years
    net_value = initial_value * (1 + gross_return - annual_fee) ** years
    return gross_value - net_value
