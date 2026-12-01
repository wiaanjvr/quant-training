import csv
import math
import statistics


def load_statement(path):
    """The quarterly capital account: quarter_end (text), called, distributed and nav (floats), in order."""
    with open(path, newline="", encoding="utf-8") as handle:
        return [
            {"quarter_end": row["quarter_end"], "called": float(row["called"]),
             "distributed": float(row["distributed"]), "nav": float(row["nav"])}
            for row in csv.DictReader(handle)
        ]


def load_index(path):
    """date -> index level."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["date"]: float(row["level"]) for row in csv.DictReader(handle)}


def smoothing_review(statement, index, alpha, previous):
    """Reported, unsmoothed and listed quarterly returns, with annual returns, volatilities and worst quarters."""
    pass


statement = load_statement("kingsbridge_quarterly.csv")
index = load_index("index.csv")
print(smoothing_review(statement, index, alpha=0.2, previous=0.033))
