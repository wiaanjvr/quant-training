import math


def put_from_call(call, spot, strike, rate, years, income=0.0):
    """The put price put-call parity requires, given the call with the same strike and expiry."""
    return call - spot * math.exp(-income * years) + strike * math.exp(-rate * years)


print(round(put_from_call(82.40, 1139.57, 1100.0, 0.03361, 0.5), 2))
