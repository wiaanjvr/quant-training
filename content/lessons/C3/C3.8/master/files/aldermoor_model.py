"""Research's DCF of Aldermoor Systems (ALD). USD millions, except per-share figures.

FY2025 is year 0 and FY2026 to FY2030 are forecast years 1 to 5. Cash flows arrive at year ends and are
discounted annually. Balance-sheet figures are at 31 December 2025; the price is the close on 30 October 2026.
"""

import numpy as np

REVENUE_0 = 1896.14     # FY2025 revenue
NWC_0 = 126.83          # FY2025 receivables + inventory - payables
NET_DEBT = 180.70       # borrowings 713.11 less cash 532.41
SHARES = 66.1207        # millions, at the FY2025 year end
PRICE = 66.43
YEARS = 5

BASE = {
    "growth": 0.06,            # revenue growth in each forecast year
    "ebitda_margin": 0.225,
    "da_pct": 0.049,           # depreciation and amortisation, share of revenue
    "capex_pct": 0.045,        # capital expenditure, share of revenue
    "nwc_pct": 0.067,          # net working capital, share of revenue
    "tax_rate": 0.245,
    "wacc": 0.085,
    "terminal_growth": 0.03,
}


def value_per_share(drivers):
    """Value per share (USD) from a complete dict of drivers with the keys of BASE.

    Raises ValueError if the WACC is not above terminal growth.
    """
    if drivers["wacc"] <= drivers["terminal_growth"]:
        raise ValueError("the WACC must be above terminal growth")
    years = np.arange(1, YEARS + 1)
    revenue = REVENUE_0 * (1 + drivers["growth"]) ** years
    depreciation = revenue * drivers["da_pct"]
    nopat = (revenue * drivers["ebitda_margin"] - depreciation) * (1 - drivers["tax_rate"])
    capex = revenue * drivers["capex_pct"]
    working_capital = revenue * drivers["nwc_pct"]
    change_in_nwc = np.diff(np.concatenate([[NWC_0], working_capital]))
    fcff = nopat + depreciation - capex - change_in_nwc
    discount = (1 + drivers["wacc"]) ** -years
    terminal = fcff[-1] * (1 + drivers["terminal_growth"]) / (drivers["wacc"] - drivers["terminal_growth"])
    enterprise_value = (fcff * discount).sum() + terminal * discount[-1]
    return float((enterprise_value - NET_DEBT) / SHARES)
