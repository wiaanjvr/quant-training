# Explore: change values, run, look at the output and the Variables panel.
# Nothing here is graded.

holdings = {"HLX": 420_000, "ORB": 310_000, "VEX": 150_000, "KST": 90_000, "MRN": 30_000}

total = sum(holdings.values())
largest = max(holdings, key=holdings.get)

print("Positions:", len(holdings))
print("Total value:", total)
print("Largest holding:", largest, "with weight", round(holdings[largest] / total, 4))

values = sorted(holdings.values(), reverse=True)
print("Values, largest first:", values)
print("Top two as a share of the book:", round(sum(values[:2]) / total, 4))
