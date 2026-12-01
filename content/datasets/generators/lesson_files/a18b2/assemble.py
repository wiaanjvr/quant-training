from pathlib import Path
frag = Path(__file__).parent / "frag"
root = Path("/Users/wiaanjvr/Documents/quant-training/content/lessons/A1/A1.B2")
imports = frag.joinpath("imports1.py").read_text()
p1 = frag.joinpath("p1_body.py").read_text()
p2 = frag.joinpath("p2_body.py").read_text()
p3 = frag.joinpath("p3_body.py").read_text()
imports3 = imports.replace("import math\n", "import math\nfrom pathlib import Path\n")

guard2_starter = '''if __name__ == "__main__":
    rows = read_positions("positions.csv")
    securities = load_securities("universe.csv")
    fx_rates = load_fx_rates("fx_rates.json")
    print(len(rows), "rows read,", len(securities), "securities,", len(fx_rates), "FX rates")
'''
guard2_solution = '''if __name__ == "__main__":
    rows = read_positions("positions.csv")
    securities = load_securities("universe.csv")
    fx_rates = load_fx_rates("fx_rates.json")
    holdings, rejects = ingest(rows, securities, fx_rates)
    print(len(rows), "rows read:", len(holdings), "accepted,", len(rejects), "rejected")
    for reject in rejects:
        print(f"  line {reject['line']:>2}: {reject['reason']}")
'''
guard3_starter = '''if __name__ == "__main__":
    rows = read_positions("positions.csv")
    holdings, rejects = ingest(rows, load_securities("universe.csv"), load_fx_rates("fx_rates.json"))
    print(len(rows), "rows read:", len(holdings), "accepted,", len(rejects), "rejected")
'''
guard3_solution = '''if __name__ == "__main__":
    result = run_ingestion("positions.csv", "universe.csv", "fx_rates.json", "output")
    print(f"{result['rows_read']} rows read: {result['accepted']} accepted, {result['rejected']} rejected")
    print("Balanced:", result["balanced"])
    for account, value in result["accounts"].items():
        print(f"  {account}  USD {value:>15,.2f}")
    print(f"  Total    USD {result['total_market_value_usd']:>15,.2f}")
    print(Path("output/holdings.csv").read_text().splitlines()[1])
'''
marker2 = "# ---- Part 2: your work starts here -------------------------------------------------\n"
marker3 = "# ---- Part 3: your work starts here -------------------------------------------------\n"
ref1 = "# ---- Reference solution to part 1 --------------------------------------------------\n\n"
ref2 = "# ---- Reference solution to part 2 --------------------------------------------------\n\n"

(root / "part2/starter.py").write_text(
    "# The ingestion script, part 2: validate every row.\n"
    "# Write clean_position and ingest to the specification, below the reference solution to part 1.\n\n"
    + imports + "\n" + ref1 + p1 + "\n\n" + marker2 + "\n\n" + guard2_starter)
(root / "part2/solution.py").write_text(
    "# The ingestion script, part 2: validate every row.\n\n"
    + imports + "\n" + ref1 + p1 + "\n\n" + "# ---- Part 2 ---------------------------------------------------------------------------\n\n" + p2 + "\n\n" + guard2_solution)
(root / "part3/starter.py").write_text(
    "# The ingestion script, part 3: load and reconcile.\n"
    "# Write add_weights, reconcile and run_ingestion to the specification,\n"
    "# below the reference solutions to parts 1 and 2.\n\n"
    + imports + "\n" + ref1 + p1 + "\n\n" + ref2 + p2 + "\n\n" + marker3 + "\n\n" + guard3_starter)
(root / "part3/solution.py").write_text(
    "# The ingestion script, part 3: load and reconcile.\n\n"
    + imports3 + "\n" + ref1 + p1 + "\n\n" + ref2 + p2 + "\n\n" + "# ---- Part 3 ---------------------------------------------------------------------------\n\n" + p3 + "\n\n" + guard3_solution)
print("assembled")
