# Assessment: what a basis point costs the Pemberton-Hales.
import numpy as np

AMOUNTS = [48_000] * 6 + [1_250_000, 2_000_000]
TIMES = [0.75, 1.75, 2.75, 3.75, 4.75, 5.75, 3.5, 12.0]


def pv(rate, amounts, times):
    """Present value of amounts due at `times` years, discounted annually at `rate`."""
    if rate <= -1:
        raise ValueError(f"a rate of {rate} is outside the domain r > -1")
    amounts, times = np.asarray(amounts, dtype=float), np.asarray(times, dtype=float)
    return float((amounts * (1 + rate) ** -times).sum())


def pv_slope(rate, amounts, times):
    """Exact derivative of pv: the power rule on each term, any real exponent, and the sum rule."""
    if rate <= -1:
        raise ValueError(f"a rate of {rate} is outside the domain r > -1")
    amounts, times = np.asarray(amounts, dtype=float), np.asarray(times, dtype=float)
    return float((-times * amounts * (1 + rate) ** (-times - 1)).sum())


def pv01(rate, amounts, times):
    """Rise in present value, GBP, for a one basis point fall in the rate, to first order."""
    return -pv_slope(rate, amounts, times) * 0.0001


def matching_maturity(rate, amounts, times):
    """Maturity T of one payment with the same value and slope: its slope is -T / (1 + r) times its value."""
    return -(1 + rate) * pv_slope(rate, amounts, times) / pv(rate, amounts, times)


rate = 0.042
print(f"Present value: GBP {pv(rate, AMOUNTS, TIMES):,.2f}")
print(f"Slope: {pv_slope(rate, AMOUNTS, TIMES):,.2f} GBP per unit of rate")
print(f"PV01: GBP {pv01(rate, AMOUNTS, TIMES):,.2f} per basis point fall")
print(f"Matching maturity: {matching_maturity(rate, AMOUNTS, TIMES):.2f} years")
