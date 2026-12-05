FUNDS = [
    {"name": "Harlow Global Equity", "returns": [0.112, -0.064, 0.151, 0.087, 0.096], "closed": False},
    {"name": "Penmore Income", "returns": [0.041, 0.022, 0.048, 0.039, 0.051], "closed": False},
    {"name": "Ravel Emerging Markets", "returns": [0.183, -0.211, -0.152], "closed": True},
    {"name": "Stannard Smaller Companies", "returns": [0.142, -0.083, 0.121, 0.066, 0.104], "closed": False},
    {"name": "Brockhurst Technology", "returns": [0.264, -0.318], "closed": True},
    {"name": "Tellis Balanced", "returns": [0.071, -0.012, 0.083, 0.052, 0.061], "closed": False},
    {"name": "Wexley Absolute Return", "returns": [0.019, -0.041, -0.022, 0.004], "closed": True},
]


def average_return(funds, as_of_start=True):
    """Mean annual return over fund-years: every fund (as_of_start) or only the funds still open."""
    years = [r for fund in funds if as_of_start or not fund["closed"] for r in fund["returns"]]
    return sum(years) / len(years)


print(f"Every fund-year: {average_return(FUNDS):.4f}; open funds only: {average_return(FUNDS, as_of_start=False):.4f}")
