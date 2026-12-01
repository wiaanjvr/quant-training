# Assessment: what the Sinclair income is worth.
import numpy as np
import pandas as pd
from scipy.integrate import quad


def accumulated_rate(t, rate_times, rates):
    """Integral of the straight-line rate path from 0 to t: the trapezoid rule is exact on a piecewise line."""
    rate_times, rates = np.asarray(rate_times, dtype=float), np.asarray(rates, dtype=float)
    knots = np.concatenate([rate_times[rate_times < t], [t]])
    return float(np.trapezoid(np.interp(knots, rate_times, rates), knots))


def discount_factor(t, rate_times, rates):
    """exp(-integral of the rate from 0 to t)."""
    return float(np.exp(-accumulated_rate(t, rate_times, rates)))


def average_rate(t, rate_times, rates):
    """Accumulated rate over t; at t = 0, its limit, the rate in force at the start."""
    if t == 0:
        return float(np.interp(0.0, rate_times, rates))
    return accumulated_rate(t, rate_times, rates) / t


def pv_income(years, income_times, income, rate_times, rates):
    """Integral of income times discount factor from 0 to `years`, told where both paths have kinks."""
    kinks = sorted({float(k) for k in list(income_times) + list(rate_times) if 0 < k < years})
    integrand = lambda t: np.interp(t, income_times, income) * discount_factor(t, rate_times, rates)
    value, _ = quad(integrand, 0, years, points=kinks or None, limit=400, epsabs=1e-9)
    return value


income_path = pd.read_csv("income_path.csv")
rate_path = pd.read_csv("rate_path.csv")
args = (income_path["time_years"], income_path["income_gbp_per_year"], rate_path["time_years"], rate_path["rate"])
value = pv_income(10, *args)
higher = pv_income(10, *args[:3], rate_path["rate"] + 0.005)
print(f"Present value over ten years: GBP {value:,.2f}")
print(f"With the rate path 50 bp higher: GBP {higher:,.2f} ({higher / value - 1:+.2%})")
