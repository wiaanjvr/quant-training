import numpy as np
import pandas as pd

from juniper_model import PRICE, value_per_share

INPUTS = ["growth", "ebitda_margin", "capex_pct", "wacc", "terminal_growth"]


def simulate_correlated(n, rng, rho):
    """n joint draws of Tobias's view with correlation rho between growth and margin, valued by the model."""
    if not -1 <= rho <= 1:
        raise ValueError(f"rho must lie between -1 and 1, not {rho}")
    z_growth, z_other = rng.standard_normal((2, n))
    z_margin = rho * z_growth + np.sqrt(1 - rho**2) * z_other
    frame = pd.DataFrame({
        "growth": 0.07 + 0.02 * z_growth,
        "ebitda_margin": 0.175 + 0.012 * z_margin,
        "capex_pct": rng.uniform(0.035, 0.05, n),
        "wacc": rng.uniform(0.06, 0.08, n),
        "terminal_growth": rng.uniform(0.02, 0.035, n),
    })
    frame["value"] = value_per_share(*[frame[column].to_numpy() for column in INPUTS])
    return frame


def fair_value_statement(values, price, step):
    """The firm's fair value statement: a range rounded outwards, a centre rounded to the step, the share of
    values below the price, and where the price sits."""
    values = np.asarray(values, dtype=float)
    p10, p50, p90 = np.percentile(values, [10, 50, 90])
    low = float(np.floor(p10 / step) * step)
    high = float(np.ceil(p90 / step) * step)
    if price < low:
        verdict = "below the range"
    elif price > high:
        verdict = "above the range"
    else:
        verdict = "within the range"
    return {
        "low": low,
        "high": high,
        "central": float(np.round(p50 / step) * step),
        "prob_below_price": round(float((values < price).mean()), 2),
        "verdict": verdict,
    }


rng = np.random.default_rng(20261201)
for rho in [0.0, 0.6]:
    simulated = simulate_correlated(20_000, rng, rho)
    statement = fair_value_statement(simulated["value"], PRICE, 5)
    print(f"rho {rho}: fair value {statement['low']:.0f} to {statement['high']:.0f}, central {statement['central']:.0f}; "
          f"price {PRICE} {statement['verdict']} ({statement['prob_below_price']:.0%} of values below it)")
