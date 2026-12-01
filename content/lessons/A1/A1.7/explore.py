# Explore: change the code, run, look at the output and the Variables panel.
# Nothing here is graded.
import csv
from pathlib import Path

# The custodian's exports are in your workspace. pathlib finds them by pattern.
for path in sorted(Path(".").glob("positions_*.csv")):
    print(path.name, "| suffix", path.suffix, "| exists", path.exists())

export = "positions_2026-01-12.csv"
print("Header line:", Path(export).read_text(encoding="utf-8").splitlines()[0])

# Reading by position, as Dev's spreadsheet did: column 3 is the quantity. It was on the 12th.
with open(export, encoding="utf-8", newline="") as handle:
    rows = list(csv.reader(handle))     # every line of the file, each as a list of text

control_total = 0.0
for row in rows[1:]:                    # rows[0] is the header line
    quantity = float(row[3])
    control_total += quantity
    print(f"{row[1]:<22}{row[2]:<6}{quantity:>10,.2f}")

print("Control total (the quantity column added up):", control_total)
