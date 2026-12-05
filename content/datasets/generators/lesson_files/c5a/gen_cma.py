"""Write the investment committee's capital market assumptions (c5_definitions.md section 1) into every C5 folder
that ships them. Run with the sandbox interpreter; it prints the table it writes."""
from c5_common import ROOT, cma_table

TARGETS = [
    "content/lessons/C5/C5.1/files",
    "content/lessons/C5/C5.1/implement/files",
    "content/lessons/C5/C5.1/apply/files",
    "content/lessons/C5/C5.1/master/files",
    "content/lessons/C5/C5.2/files",
    "content/lessons/C5/C5.2/implement/files",
    "content/lessons/C5/C5.2/apply/files",
    "content/lessons/C5/C5.2/master/files",
]

if __name__ == "__main__":
    table = cma_table()
    print(table.to_string())
    for target in TARGETS:
        folder = ROOT / target
        folder.mkdir(parents=True, exist_ok=True)
        table.to_csv(folder / "capital_market_assumptions.csv", index=False)
