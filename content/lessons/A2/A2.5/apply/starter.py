# The fee run: write management_fee, build_calculators and fee_run to Dev's specification.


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
