def value_driver_terminal(nopat_next, terminal_growth, ronic, wacc):
    """Terminal value when growth requires reinvesting g / RONIC of each year's NOPAT."""
    if terminal_growth >= wacc:
        raise ValueError(f"terminal growth {terminal_growth} must be below the WACC {wacc}")
    if ronic <= 0:
        raise ValueError("the return on new capital must be positive")
    if terminal_growth > ronic:
        raise ValueError("growth above the return on new capital would need more than the whole NOPAT reinvested")
    return nopat_next * (1 - terminal_growth / ronic) / (wacc - terminal_growth)


def implied_ronic(nopat, d_and_a, capex, change_nwc, terminal_growth):
    """Return on new capital implied by growing a final forecast year at terminal_growth for ever."""
    reinvestment = capex - d_and_a + change_nwc
    if not ((terminal_growth > 0 and reinvestment > 0) or (terminal_growth < 0 and reinvestment < 0)):
        raise ValueError("growth and net reinvestment must have the same sign")
    return terminal_growth / (reinvestment / nopat)


# Scratch area: BKL's FY2030 forecast, ZAR millions.
nopat, g, wacc = 164.33, 0.05, 0.144
print("Implied return on new capital:", round(implied_ronic(nopat, 81.38, 109.78, 9.96, g), 4))
for label, ronic in [("earning the WACC", wacc), ("earning FY2025's ROIC", 0.121)]:
    print(f"Terminal value, new capital {label}:", round(value_driver_terminal(nopat * (1 + g), g, ronic, wacc), 2))
