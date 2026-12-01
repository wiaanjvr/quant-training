def growth_in_multiple(multiple, final_ebitda, final_fcff, rate):
    """Perpetual growth implied by an exit multiple."""
    tv = multiple * final_ebitda
    return (rate * tv - final_fcff) / (tv + final_fcff)


def multiple_for_growth(growth, final_ebitda, final_fcff, rate):
    """EV/EBITDA multiple implied by perpetual growth."""
    if growth >= rate:
        raise ValueError("growth must be below the discount rate")
    return final_fcff * (1 + growth) / (rate - growth) / final_ebitda
