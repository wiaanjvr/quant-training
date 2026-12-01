import matplotlib.pyplot as plt
import numpy as np

SECOND = 31_536_000   # compounding periods in a 365-day year, one a second


def compound_value(principal, rate, years, m):
    """Value of a deposit compounded m times a year; m may be an array. Accurate for m up to 10**18."""
    periods = np.asarray(m, dtype=float)
    if np.any(rate <= -periods):
        raise ValueError(f"a rate of {rate} is outside the domain for {m} periods a year")
    # (1 + r/m)^(mT) = exp(mT ln(1 + r/m)); log1p never forms 1 + r/m, so nothing is lost for large m.
    return principal * np.exp(periods * years * np.log1p(rate / periods))


def continuous_value(principal, rate, years):
    """Value under continuous compounding: the limit of compound_value as m grows."""
    return principal * np.exp(rate * years)


def continuous_rate(rate, m):
    """The continuously compounded rate equivalent to `rate` compounded m times a year."""
    periods = np.asarray(m, dtype=float)
    if np.any(rate <= -periods):
        raise ValueError(f"a rate of {rate} is outside the domain for {m} periods a year")
    return periods * np.log1p(rate / periods)


def periodic_rate(continuous, m):
    """The rate compounded m times a year equivalent to the continuously compounded rate `continuous`."""
    periods = np.asarray(m, dtype=float)
    return periods * np.expm1(continuous / periods)


def compounding_figure(principal, rate, years, frequencies):
    """Value against compounding frequency on a log x-axis, with the continuous limit as a horizontal line."""
    frequencies = np.asarray(frequencies, dtype=float)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(frequencies, compound_value(principal, rate, years, frequencies), marker="o", label="compounded m times a year")
    ax.axhline(continuous_value(principal, rate, years), linestyle="--", label="continuous limit")
    ax.set_xscale("log")
    ax.set_title(f"{rate:.2%} for {years} years: value against compounding frequency")
    ax.set_xlabel("compounding periods a year (log scale)")
    ax.set_ylabel("value at maturity")
    ax.legend()
    return fig


# Try your functions here. Run executes this file; Submit assesses the functions.
for m in [1, 12, 365, SECOND]:
    print(f"{m:>12,}  {compound_value(1_000_000, 0.04, 10, m):,.2f}")
print(f"{'continuous':>12}  {continuous_value(1_000_000, 0.04, 10):,.2f}")
fig = compounding_figure(1_000_000, 0.04, 10, [1, 2, 4, 12, 52, 365, 8_760, 525_600, SECOND])
