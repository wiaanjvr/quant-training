from scipy.interpolate import interp1d

VALUES_M = [5, 10, 25, 50]
FEES_BPS = [80, 70, 55, 45]
CURVE = interp1d(VALUES_M, FEES_BPS, bounds_error=False, fill_value=(FEES_BPS[0], FEES_BPS[-1]))


def sliding_fee_bps(value_m):
    """Annual fee in basis points for an account worth `value_m` million, on the agreed sliding scale."""
    return float(CURVE(value_m))
