"""Research's DCF of Juniper Foods (JNF). USD millions, except per-share figures.

FY2025 is year 0 and FY2026 to FY2030 are forecast years 1 to 5; cash flows arrive at year ends and are
discounted annually. Balance-sheet figures are at 31 December 2025; the price is the close on 30 October 2026.

`value_per_share` accepts floats or NumPy arrays for its five arguments. Arrays must broadcast together,
and the result has their broadcast shape: one value per set of inputs.
"""

import numpy as np

REVENUE_0 = 456.18      # FY2025 revenue
NWC_0 = 43.04           # FY2025 receivables + inventory - payables
NET_DEBT = 131.13       # borrowings 164.68 less cash 33.55
SHARES = 11.0719        # millions, at the FY2025 year end
PRICE = 132.57
YEARS = 5

DA_PCT = 0.037          # depreciation and amortisation, share of revenue (held fixed)
NWC_PCT = 0.094         # net working capital, share of revenue (held fixed)
TAX_RATE = 0.212        # held fixed

# The research note's inputs, which give its fair value of 147.32.
NOTE = {"growth": 0.08, "ebitda_margin": 0.18, "capex_pct": 0.042, "wacc": 0.06358, "terminal_growth": 0.03}


def value_per_share(growth, ebitda_margin, capex_pct, wacc, terminal_growth):
    """Value per share (USD). Every argument is a float or an array; the WACC must exceed terminal growth."""
    inputs = np.broadcast_arrays(*[np.asarray(x, dtype=float) for x in (growth, ebitda_margin, capex_pct, wacc, terminal_growth)])
    growth, ebitda_margin, capex_pct, wacc, terminal_growth = [x[..., None] for x in inputs]
    if np.any(wacc <= terminal_growth):
        raise ValueError("the WACC must exceed terminal growth in every case")
    years = np.arange(1, YEARS + 1)
    revenue = REVENUE_0 * (1 + growth) ** years
    depreciation = revenue * DA_PCT
    nopat = (revenue * ebitda_margin - depreciation) * (1 - TAX_RATE)
    capex = revenue * capex_pct
    working_capital = revenue * NWC_PCT
    opening = np.concatenate([np.full(working_capital[..., :1].shape, NWC_0), working_capital[..., :-1]], axis=-1)
    fcff = nopat + depreciation - capex - (working_capital - opening)
    discount = (1 + wacc) ** -years
    terminal = fcff[..., -1] * (1 + terminal_growth[..., 0]) / (wacc[..., 0] - terminal_growth[..., 0])
    enterprise_value = (fcff * discount).sum(axis=-1) + terminal * discount[..., -1]
    per_share = (enterprise_value - NET_DEBT) / SHARES
    return float(per_share) if per_share.ndim == 0 else per_share
