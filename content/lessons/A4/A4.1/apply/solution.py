"""Quarterly management fees: one calculation, one schedule."""

QUARTERS_PER_YEAR = 4

# Service level -> (annual fee rate as a decimal of portfolio value, minimum fee per quarter).
# Fees and minimums are in the account's own currency.
FEE_SCHEDULE = {
    "discretionary": (0.0100, 250.0),
    "advisory": (0.0065, 250.0),
    "execution": (0.0025, 100.0),
}


def quarterly_fee(value: float, service: str) -> float:
    """Fee for one quarter on a portfolio worth `value`, in the account's currency, to the cent.

    A quarter of the service level's annual rate, but never less than its minimum.
    """
    annual_rate, minimum_fee = FEE_SCHEDULE[service]
    return round(max(value * annual_rate / QUARTERS_PER_YEAR, minimum_fee), 2)


def quarterly_fees(accounts: list[dict]) -> dict[str, float]:
    """Quarterly fee for each account, keyed by account id.

    An account whose service level is not in the schedule is left out, as it always has been.
    That is a defect: it has been reported to Dev and will be fixed in a change of its own.
    """
    return {
        account["account"]: quarterly_fee(account["value"], account["service"])
        for account in accounts
        if account["service"] in FEE_SCHEDULE
    }


# ---- Safety net: written against the original `fees` before anything was changed -----------


def test_each_service_level_charges_a_quarter_of_its_own_rate() -> None:
    """1.00%, 0.65% and 0.25% a year, charged a quarter at a time."""
    accounts = [
        {"account": "A", "service": "discretionary", "value": 2_400_000.00},
        {"account": "B", "service": "advisory", "value": 2_400_000.00},
        {"account": "C", "service": "execution", "value": 2_400_000.00},
    ]
    assert quarterly_fees(accounts) == {"A": 6000.0, "B": 3900.0, "C": 1500.0}


def test_small_accounts_pay_the_minimum() -> None:
    """250 a quarter for discretionary and advisory, 100 for execution only."""
    accounts = [
        {"account": "A", "service": "discretionary", "value": 62_000.00},
        {"account": "B", "service": "advisory", "value": 62_000.00},
        {"account": "C", "service": "execution", "value": 100_000.00},
        {"account": "D", "service": "discretionary", "value": 100_000.00},  # exactly at the minimum
    ]
    assert quarterly_fees(accounts) == {"A": 250, "B": 250, "C": 100, "D": 250}


def test_fees_are_rounded_to_the_cent() -> None:
    """1,234,567.89 at 0.65% a year is 2,006.1728 a quarter before rounding."""
    assert quarterly_fees([{"account": "A", "service": "advisory", "value": 1_234_567.89}]) == {"A": 2006.17}


def test_unknown_service_levels_are_left_out() -> None:
    """Existing behaviour, pinned so that nobody changes it by accident."""
    accounts = [
        {"account": "A", "service": "custody", "value": 900_000.00},
        {"account": "B", "service": "execution", "value": 310_000.00},
    ]
    assert quarterly_fees(accounts) == {"B": 193.75}


test_each_service_level_charges_a_quarter_of_its_own_rate()
test_small_accounts_pay_the_minimum()
test_fees_are_rounded_to_the_cent()
test_unknown_service_levels_are_left_out()
print("Behaviour unchanged")

ACCOUNTS = [
    {"account": "OKA-001", "service": "discretionary", "value": 2_400_000.00},
    {"account": "OKA-002", "service": "execution", "value": 310_000.00},
    {"account": "HAR-001", "service": "advisory", "value": 1_234_567.89},
    {"account": "LIN-004", "service": "discretionary", "value": 62_000.00},
    {"account": "NAI-002", "service": "custody", "value": 900_000.00},
]

print(quarterly_fees(ACCOUNTS))
