import numpy as np


def multi_stage_value(last_dividend, growth_path, terminal_growth, rate):
    """Explicit dividend growth year by year, then a constant terminal growth for ever.

    Returns {"explicit": ..., "terminal": ..., "value": ...}, all present values today.
    """
    if terminal_growth >= rate:
        raise ValueError(
            f"terminal growth {terminal_growth} must be below the required return {rate}: the stream has no finite value"
        )
    path = np.array(growth_path, dtype=float)            # a new array: the caller's list is untouched
    n = len(path)
    years = np.arange(1, n + 1)
    dividends = last_dividend * np.cumprod(1 + path)
    explicit = float((dividends / (1 + rate) ** years).sum())

    final_dividend = dividends[-1] if n else last_dividend
    terminal_at_n = final_dividend * (1 + terminal_growth) / (rate - terminal_growth)   # a Gordon value at year n
    terminal = float(terminal_at_n / (1 + rate) ** n)
    return {"explicit": explicit, "terminal": terminal, "value": explicit + terminal}


# Scratch area: Highveld Utilities, FY2025 dividend ZAR 17.7946, required return 11.65%,
# growth 12%, 10%, 8%, 7%, 6%, then 5% for ever.
highveld = multi_stage_value(17.7946, [0.12, 0.10, 0.08, 0.07, 0.06], 0.05, 0.1165)
print("Value, ZAR per share:", round(highveld["value"], 2))
print("Share from the terminal term:", round(highveld["terminal"] / highveld["value"], 3))
