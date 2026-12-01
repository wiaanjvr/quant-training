from functools import partial


def management_fee(value, rate, minimum=0.0):
    """Return the annual fee in the currency of `value`: value * rate, but never less than `minimum`."""
    return max(value * rate, minimum)


def build_calculators(terms):
    """Return a dict of client -> calculator, a function of the portfolio value giving the annual fee.

    Each calculator stores its own rate and minimum when it is built, so later edits to `terms`
    cannot reach it.
    """
    return {
        client: partial(management_fee, rate=mandate["rate"], minimum=mandate["minimum"])
        for client, mandate in terms.items()
    }


def fee_run(portfolios, calculators):
    """Return new records {"client", "value", "fee"}, largest annual fee first. Inputs are unchanged."""
    records = [
        {
            "client": portfolio["client"],
            "value": portfolio["value"],
            "fee": calculators[portfolio["client"]](portfolio["value"]),
        }
        for portfolio in portfolios
    ]
    return sorted(records, key=lambda record: record["fee"], reverse=True)


# Scratch area: this quarter's four mandates. All four report in US dollars, so their fees can be
# added together; never total across currencies without converting first.
terms = {
    "Okafor Family Trust": {"rate": 0.0075, "minimum": 25_000.0},
    "Marchetti Family Office": {"rate": 0.0060, "minimum": 50_000.0},
    "Lindqvist Estate": {"rate": 0.0100, "minimum": 15_000.0},
    "Hartwell Family Office": {"rate": 0.0085, "minimum": 20_000.0},
}
portfolios = [
    {"client": "Okafor Family Trust", "value": 6_930_000.0},
    {"client": "Marchetti Family Office", "value": 48_200_000.0},
    {"client": "Lindqvist Estate", "value": 1_150_000.0},
    {"client": "Hartwell Family Office", "value": 2_400_000.0},
]

run = fee_run(portfolios, build_calculators(terms))
for record in run:
    print(f"{record['client']:<26}{record['fee']:>12,.2f}")
print(f"{'Total (USD)':<26}{sum(record['fee'] for record in run):>12,.2f}")
