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


def annualised(returns):
    """Quarterly returns compounded and annualised: the product of growth factors to the power 4 / n."""
    return math.prod(1 + r for r in returns) ** (4 / len(returns)) - 1


def smoothing_review(statement, index, alpha, previous):
    """Reported, unsmoothed and listed quarterly returns, with annual returns, volatilities and worst quarters."""
    reported, listed = [], []
    for before, now in zip(statement, statement[1:]):
        reported.append((now["nav"] + now["distributed"] - now["called"]) / before["nav"] - 1)
        listed.append(index[now["quarter_end"]] / index[before["quarter_end"]] - 1)
    predecessors = [previous] + reported[:-1]
    unsmoothed = [(r - (1 - alpha) * p) / alpha for r, p in zip(reported, predecessors)]
    review = {"reported": reported, "unsmoothed": unsmoothed, "listed": listed}
    for name in ("reported", "unsmoothed"):
        review[f"annual_{name}"] = annualised(review[name])
    for name in ("reported", "unsmoothed", "listed"):
        review[f"vol_{name}"] = statistics.stdev(review[name]) * math.sqrt(4)
        review[f"worst_{name}"] = min(review[name])
    return review


statement = load_statement("kingsbridge_quarterly.csv")
index = load_index("index.csv")
review = smoothing_review(statement, index, alpha=0.2, previous=0.033)
print(f"Reported: {review['annual_reported']:.1%} a year, volatility {review['vol_reported']:.1%}, worst quarter {review['worst_reported']:+.1%}")
print(f"Unsmoothed: volatility {review['vol_unsmoothed']:.1%}, worst quarter {review['worst_unsmoothed']:+.1%}")
print(f"Listed shares: volatility {review['vol_listed']:.1%}, worst quarter {review['worst_listed']:+.1%}")
