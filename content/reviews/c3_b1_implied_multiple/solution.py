# The adviser's model, GBP millions: next year's FCFF, the last forecast year's EBITDA, WACC and growth.
fcff_next, ebitda_last, wacc, terminal_growth = 9.4, 14.2, 0.09, 0.03


def implied_exit_multiple(fcff_next, ebitda_last, wacc, terminal_growth):
    """Terminal value as a multiple of the last forecast year's EBITDA."""
    if wacc <= terminal_growth:
        raise ValueError("The WACC must be above terminal growth for a perpetuity to have a value.")
    return fcff_next / (wacc - terminal_growth) / ebitda_last


print(implied_exit_multiple(fcff_next, ebitda_last, wacc, terminal_growth))
