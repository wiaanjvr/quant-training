import numpy as np


def present_value(cash_flows, rate):
    """Value today of cash flows received at the ends of years 1, 2, 3, ..., discounted at `rate`."""
    flows = np.asarray(cash_flows, dtype=float)
    years = np.arange(1, len(flows) + 1)
    return float((flows / (1 + rate) ** years).sum())


def gordon_value(last_dividend, rate, growth):
    """Value today of a dividend last paid at `last_dividend`, growing at `growth` for ever, at `rate`."""
    if growth >= rate:
        raise ValueError(f"growth {growth} must be below the required return {rate}: the stream has no finite value")
    next_dividend = last_dividend * (1 + growth)
    return next_dividend / (rate - growth)


# Scratch area: Eastmere Water, FY2025 dividend USD 3.3283, 7% required return, 3% growth.
print("Eastmere Water, USD per share:", round(gordon_value(3.3283, 0.07, 0.03), 2))
