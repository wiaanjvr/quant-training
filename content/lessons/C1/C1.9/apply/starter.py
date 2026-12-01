import csv


def load_statement(path):
    """Rows in file order: year (int), called, distributed and nav (floats)."""
    pass


def j_curve(statement):
    """One dict per year: year, cumulative, dpi, tvpi and irr (None for the first year)."""
    pass


def summary(statement, commitment):
    """Totals, unfunded commitment, multiples, IRR, trough and break-even year."""
    pass


statement = load_statement("kingsbridge_annual.csv")
print(j_curve(statement))
print(summary(statement, 10_000_000))
