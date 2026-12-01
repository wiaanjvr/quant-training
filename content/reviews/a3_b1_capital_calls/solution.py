import pandas as pd
from scipy import optimize


def commitment_return(flows, end_date, end_value):
    """Money-weighted return, as a decimal for the whole period, of the trust's commitment to the fund."""
    start = flows.index[0]
    period = (pd.Timestamp(end_date) - start).days
    remaining = (period - (flows.index - start).days.to_numpy()) / period
    amounts = flows.to_numpy(dtype=float)

    def shortfall(rate):
        return (amounts * (1 + rate) ** remaining).sum() - end_value

    return float(optimize.brentq(shortfall, -0.99, 10.0))


calls = pd.Series([2_000_000.0, 1_500_000.0, -600_000.0], index=pd.to_datetime(["2025-03-03", "2025-09-01", "2026-06-15"]))
print(round(commitment_return(calls, pd.Timestamp("2026-10-30"), 3_350_000.0), 4))
