import pandas as pd


def max_investable(sectors, max_position, max_sector, exclude):
    """Largest total long-only weight the position limit, sector cap and exclusions allow."""
    counts = {}
    for ticker, sector in sectors.items():
        if ticker not in exclude:
            counts[sector] = counts.get(sector, 0) + 1
    return sum(min(max_sector, max_position * count) for count in counts.values())


securities = pd.read_csv("securities.csv")
gbp = securities[securities["currency"] == "GBP"]
print(max_investable(dict(zip(gbp["ticker"], gbp["sector"])), 0.10, 0.25, ["BRE", "MDO"]))
