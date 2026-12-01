import matplotlib.pyplot as plt
import numpy as np


def fee_drag_chart(years, gross_rate, fee):
    """Growth of 100 before and after an annual fee, on a log axis. Returns the Figure."""
    t = np.arange(years + 1)
    before = 100 * (1 + gross_rate) ** t
    after = 100 * ((1 + gross_rate) * (1 - fee)) ** t

    fig, ax = plt.subplots()
    ax.plot(t, before, label="Before fees")
    ax.plot(t, after, label="After fees")
    ax.set_yscale("log")
    ax.set_xlabel("Years")
    ax.set_ylabel("Value of 100 invested")
    ax.set_title(f"After {years} years: {before[-1]:.1f} before fees, {after[-1]:.1f} after")
    ax.legend()
    return fig


# Try it: thirty years at 7% gross, with a 1% annual fee.
fig = fee_drag_chart(30, 0.07, 0.01)
