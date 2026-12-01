# The firm's package is the folder `vh` in your workspace:
#
#   vh/
#     __init__.py
#     returns.py       simple_return, total_return, chain_returns, annualise
#     formatting.py    as_percent, as_money

# Step 1: import what you need from the package here.


def performance_line(client, start_value, end_value, income=0.0):
    """One line for the month-end note: '<client>: <total return as a percentage>'."""
    # Replace the line below. The calculation and the formatting already exist in the package.
    return ""


def describe_module(module):
    """One line about a module object: '<name> (<file name>): <public names>'."""
    return ""


if __name__ == "__main__":
    # This block runs when the file is run directly. It is skipped when the file is imported.
    print(performance_line("Okafor Family Trust", 4_200_000.0, 4_452_000.0, 42_000.0))
