"""The quality screen from Screener v0, after Tobias's review."""

MAX_PE = 15.0  # a price/earnings ratio above this is too expensive for the quality screen
MAX_DEBT_TO_EQUITY = 1.5  # total debt divided by shareholders' equity
MIN_MARKET_CAP_M = 500.0  # market capitalisation, in millions


def passes_screen(company: dict) -> bool:
    """True if a company is profitable, not expensive, not over-borrowed and large enough."""
    if company["pe"] is None:
        return False  # loss-making: the P/E is undefined, which is not the same as cheap
    if company["pe"] <= 0:
        return False
    if company["pe"] > MAX_PE:
        return False
    if company["debt_to_equity"] > MAX_DEBT_TO_EQUITY:
        return False
    return company["market_cap_m"] >= MIN_MARKET_CAP_M


def shortlist(companies: list[dict]) -> list[str]:
    """Tickers of the companies that pass the quality screen, in the order given."""
    return [company["ticker"] for company in companies if passes_screen(company)]


# ---- Safety net ---------------------------------------------------------------------------
# What this code did before anyone tidied it, recorded from a run of the original.
# Run after every step. If an assert fails, the last thing you changed is the cause.
RECORDED = [
    ({"ticker": "NGB", "pe": 12.7, "debt_to_equity": 0.49, "market_cap_m": 8432.8}, True),
    ({"ticker": "ALD", "pe": 18.0, "debt_to_equity": 0.39, "market_cap_m": 4392.4}, False),
    ({"ticker": "HLD", "pe": None, "debt_to_equity": 0.46, "market_cap_m": 4419.9}, False),
    ({"ticker": "KSC", "pe": 7.0, "debt_to_equity": 1.63, "market_cap_m": 534.6}, False),
    ({"ticker": "TMH", "pe": 9.7, "debt_to_equity": 0.31, "market_cap_m": 412.0}, False),
    ({"ticker": "HXR", "pe": -2.8, "debt_to_equity": 0.66, "market_cap_m": 1603.3}, False),
    ({"ticker": "BRE", "pe": 15.0, "debt_to_equity": 1.5, "market_cap_m": 500.0}, True),
    ({"ticker": "MSG", "pe": 12.0, "debt_to_equity": 1.4, "market_cap_m": 5200.0}, True),
]

for company, expected in RECORDED:
    assert passes_screen(company) == expected, f"behaviour changed for {company['ticker']}"
assert shortlist([company for company, expected in RECORDED]) == ["NGB", "BRE", "MSG"], "the shortlist changed"
print("Behaviour unchanged on", len(RECORDED), "recorded companies")
