import numpy as np


def multi_stage_value(last_dividend, growth_path, terminal_growth, rate):
    """Explicit dividend growth year by year, then a constant terminal growth for ever.

    Returns {"explicit": ..., "terminal": ..., "value": ...}, all present values today.
    """
    ...


# Scratch area: Highveld Utilities, FY2025 dividend ZAR 17.7946, required return 11.65%,
# growth 12%, 10%, 8%, 7%, 6%, then 5% for ever.
