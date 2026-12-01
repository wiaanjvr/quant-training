# Reconciling three years of interest: rates_in_force, accumulated_rate, running_accumulation, interest,
# trapezoid_accumulation and RECONCILED, to Dev's specification.
import numpy as np
import pandas as pd


def published(curves, currency, tenor):
    """The published yields for one currency and tenor, indexed by business day."""
    chosen = curves[(curves["currency"] == currency) & (curves["tenor"] == tenor)]
    return chosen.set_index("date")["yield"].sort_index()


def rates_in_force(curves, currency, tenor):
    """The rate in force on every calendar day from the first date to the day before the last: a step function."""
    series = published(curves, currency, tenor)
    days = pd.date_range(series.index[0], series.index[-1], freq="D")
    return series.reindex(days).ffill().iloc[:-1]


def accumulated_rate(rates, basis):
    """Integral of a step-function rate: each day contributes its rate times one day, in years."""
    return float((rates / basis).sum())


def running_accumulation(rates, basis):
    """Accumulated rate up to the end of each day; its daily differences times the basis are the rates."""
    return (rates / basis).cumsum()


def interest(principal, rates, basis):
    """Interest in pounds: compounded daily, compounded continuously, and never compounded."""
    accumulated = accumulated_rate(rates, basis)
    return {"daily": float(principal * (np.prod(1 + rates.to_numpy() / basis) - 1)),
            "continuous": float(principal * np.expm1(accumulated)),
            "simple": float(principal * accumulated)}


def trapezoid_accumulation(curves, currency, tenor, basis):
    """The trapezoid rule over the published business-day rates: a straight line across every weekend."""
    series = published(curves, currency, tenor)
    times = (series.index - series.index[0]).days.to_numpy() / basis
    return float(np.trapezoid(series.to_numpy(), times))


curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
rates = rates_in_force(curves, "GBP", "3M")
results = interest(2_000_000, rates, 365)
RECONCILED = min(results, key=lambda key: abs(results[key] - 271_924.71))
print(f"{len(rates)} days; accumulated rate {accumulated_rate(rates, 365):.6f}")
print({key: round(value, 2) for key, value in results.items()}, "->", RECONCILED)
print(f"Trapezoid over business days: {trapezoid_accumulation(curves, 'GBP', '3M', 365):.6f}")
