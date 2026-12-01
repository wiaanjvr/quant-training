def terminal_value_growth(final_fcff, wacc, terminal_growth):
    """Perpetuity-growth terminal value at the end of the forecast."""
    if terminal_growth >= wacc:
        raise ValueError(f"terminal growth {terminal_growth} must be below the WACC {wacc}")
    return final_fcff * (1 + terminal_growth) / (wacc - terminal_growth)


def terminal_value_multiple(final_ebitda, multiple):
    """Exit-multiple terminal value at the end of the forecast."""
    return final_ebitda * multiple


def implied_growth(terminal_value, final_fcff, wacc):
    """Perpetual growth rate that the perpetuity formula would need to give terminal_value."""
    return (wacc * terminal_value - final_fcff) / (terminal_value + final_fcff)


def implied_multiple(terminal_value, final_ebitda):
    """EV/EBITDA multiple that a terminal value represents."""
    return terminal_value / final_ebitda


# Scratch area: BKL, FY2030 FCFF 125.96 and EBITDA 304.95 (ZAR millions), WACC 14.4%.
tv_growth = terminal_value_growth(125.96, 0.144, 0.05)
tv_exit = terminal_value_multiple(304.95, 10.4)
print("Perpetuity at 5%:", round(tv_growth, 2), "| implied multiple", round(implied_multiple(tv_growth, 304.95), 2))
print("Exit at 10.4x:   ", round(tv_exit, 2), "| implied growth", round(implied_growth(tv_exit, 125.96, 0.144), 4))
