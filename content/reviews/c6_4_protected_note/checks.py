import numpy as np

from qcheck import check, expect


def reference(returns, notional, price, confidence):
    payoff = np.array([0.95 if r <= 0 else min(0.95 + 1.5 * r, 1.20) for r in returns])
    pnl = np.sort(notional * (payoff - price))
    h = (len(pnl) - 1) * (1 - confidence)
    lo = int(np.floor(h))
    return float(-(pnl[lo] + (h - lo) * (pnl[min(lo + 1, len(pnl) - 1)] - pnl[lo])))


@check("Dev's scenarios at 95% and 99%", concept="risk.monte_carlo_var",
       feedback="Map each simulated return to the note's payoff (0.95 on a fall, 0.95 + 1.5 x the rise, never above 1.20), "
       "then take minus the (1 - confidence) quantile of notional x (payoff - price).")
def scenarios(s):
    rng = np.random.default_rng(20261229)
    returns = rng.normal(0.004, 0.045, 100_000)
    for c in (0.95, 0.99):
        expect.close(s.call("protected_note_var", returns, 1_000_000, 0.99, c), reference(returns, 1_000_000, 0.99, c),
                     rel=1e-9, what=f"protected_note_var(scenarios, 1_000_000, 0.99, {c})")


@check("The payoff's three pieces", category="edge", concept="risk.monte_carlo_var",
       feedback="A fall pays the protection, 0.95; a rise of 10% pays 1.10; a rise of 20% or more pays the cap, 1.20.")
def pieces(s):
    returns = np.array([0.10, 0.10, 0.10, 0.10, 0.10, 0.25, 0.25, 0.25, -0.30, 0.10, 0.10])
    expect.close(s.call("protected_note_var", returns, 100.0, 1.0, 0.90), reference(returns, 100.0, 1.0, 0.90), rel=1e-9,
                 what="protected_note_var(eleven returns, 100.0, 1.0, 0.90)")


@check("A strong market: VaR can be negative", category="edge", concept="risk.monte_carlo_var",
       feedback="If even the 5% worst scenario gains, VaR is negative: report it as computed, never floored at zero.")
def negative(s):
    returns = np.linspace(0.05, 0.30, 1001)
    expect.close(s.call("protected_note_var", returns, 1_000_000, 0.98, 0.95), reference(returns, 1_000_000, 0.98, 0.95),
                 rel=1e-9, what="protected_note_var(only rising scenarios, 1_000_000, 0.98, 0.95)")
