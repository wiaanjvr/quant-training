"""Weekly concentration exceptions for one client portfolio, reported in US dollars."""

USD_PER_UNIT = {"USD": 1.0, "GBP": 1.27, "EUR": 1.08, "ZAR": 0.055}  # US dollars per one unit of each currency

# Limits are shares of the portfolio's total value, as decimals.
POSITION_WARNING_WEIGHT = 0.10  # a single position above this is flagged
POSITION_BREACH_WEIGHT = 0.20  # a single position above this breaches the mandate
SECTOR_LIMIT_WEIGHT = 0.30  # a sector above this is flagged


def usd_value(holding: dict) -> float:
    """Market value of one holding, in US dollars.

    A holding in a currency with no rate is valued at zero, exactly as the original report did.
    That hides it from every limit. It has been reported to Ingrid and is not changed here.
    """
    return holding["value"] * USD_PER_UNIT.get(holding["currency"], 0)


def as_percent(weight: float) -> str:
    """A weight (a decimal) as text with one decimal place: 0.2465 becomes '24.7%'."""
    return f"{weight:.1%}"


def position_lines(holdings: list[dict], total: float) -> list[str]:
    """One line per position above the warning weight, in the order held. `total` is in US dollars."""
    lines = []
    for holding in holdings:
        weight = usd_value(holding) / total
        if weight > POSITION_WARNING_WEIGHT:
            level = "BREACH" if weight > POSITION_BREACH_WEIGHT else "WARNING"
            lines.append(f"{holding['ticker']} {level} {as_percent(weight)}")
    return lines


def sector_values(holdings: list[dict]) -> dict[str, float]:
    """US-dollar value of each sector, in the order the sectors first appear."""
    values: dict[str, float] = {}
    for holding in holdings:
        values[holding["sector"]] = values.get(holding["sector"], 0) + usd_value(holding)
    return values


def sector_lines(holdings: list[dict], total: float) -> list[str]:
    """One line per sector above the sector limit. `total` is in US dollars."""
    return [
        f"SECTOR {sector} {as_percent(value / total)}"
        for sector, value in sector_values(holdings).items()
        if value / total > SECTOR_LIMIT_WEIGHT
    ]


def concentration_report(holdings: list[dict]) -> list[str]:
    """Concentration exceptions for one portfolio: position lines first, then sector lines.

    Each holding carries its market value in its own currency; weights are shares of the US-dollar
    total. A portfolio whose total is not positive has no meaningful weights and reports nothing.
    """
    total = sum(usd_value(holding) for holding in holdings)
    if total <= 0:
        return []
    return position_lines(holdings, total) + sector_lines(holdings, total)


# ---- Safety net: written against the original `rpt` before anything was changed -----------


def holding(ticker: str, sector: str, currency: str, value: float) -> dict:
    """One holding record, as the custodian's file provides it."""
    return {"ticker": ticker, "sector": sector, "currency": currency, "value": value}


def test_last_friday_is_unchanged() -> None:
    """The real report for the Okafor Family Trust, recorded from the original."""
    assert concentration_report(HOLDINGS) == [
        "ALD BREACH 24.7%",
        "BWS WARNING 12.0%",
        "NGB WARNING 12.0%",
        "DVR WARNING 10.3%",
        "MSG BREACH 27.6%",
        "SECTOR Technology 44.1%",
    ]


def test_a_weight_exactly_on_a_limit_is_not_over_it() -> None:
    """10%, 20% and 30% exactly: no warning at 10%, a warning (not a breach) at 20%, no sector line at 30%."""
    book = [
        holding("AAA", "Energy", "USD", 100.0),
        holding("BBB", "Energy", "USD", 200.0),
        holding("CCC", "Materials", "USD", 90.0),
        holding("DDD", "Healthcare", "USD", 610.0),
    ]
    assert concentration_report(book) == ["BBB WARNING 20.0%", "DDD BREACH 61.0%", "SECTOR Healthcare 61.0%"]


def test_other_currencies_are_converted_before_weighing() -> None:
    """100 pounds is 127 dollars: 38.8% of a 327-dollar book, not 33.3% of a 300-unit one."""
    book = [holding("AAA", "Energy", "GBP", 100.0), holding("BBB", "Materials", "USD", 200.0)]
    assert concentration_report(book) == [
        "AAA BREACH 38.8%",
        "BBB BREACH 61.2%",
        "SECTOR Energy 38.8%",
        "SECTOR Materials 61.2%",
    ]


def test_quirks_are_pinned() -> None:
    """Existing behaviour that may be wrong, pinned so that it cannot change by accident."""
    assert concentration_report([]) == []
    assert concentration_report([holding("AAA", "Energy", "USD", -50.0)]) == []
    unknown_currency = [holding("AAA", "Energy", "CHF", 900.0), holding("BBB", "Energy", "USD", 100.0)]
    assert concentration_report(unknown_currency) == ["BBB BREACH 100.0%", "SECTOR Energy 100.0%"]


# Last Friday's holdings for the Okafor Family Trust: market value in each holding's own currency.
HOLDINGS = [
    holding("ALD", "Technology", "USD", 1_250_000.00),
    holding("BWS", "Technology", "GBP", 480_000.00),
    holding("NGB", "Consumer Staples", "USD", 610_000.00),
    holding("DVR", "Industrials", "ZAR", 9_500_000.00),
    holding("HLD", "Technology", "EUR", 350_000.00),
    holding("MSG", "Utilities", "USD", 1_400_000.00),
    holding("KSC", "Financials", "USD", 300_000.00),
]

test_last_friday_is_unchanged()
test_a_weight_exactly_on_a_limit_is_not_over_it()
test_other_currencies_are_converted_before_weighing()
test_quirks_are_pinned()
print("Behaviour unchanged")

for line in concentration_report(HOLDINGS):
    print(line)
