"""Compose solution_partN.py and starter_partN.py from the part bodies."""
from pathlib import Path
HERE = Path(__file__).resolve().parent
p1 = (HERE / "solution_part1.py").read_text()
ref1 = p1[: p1.index('for ticker in sorted(p.stem for p in Path("filings")')].rstrip() + "\n"
ref1 = ref1.replace("# Part 1: The statement loader.\n", "# ---- Part 1: the statement loader (research's reference solution) ----------------------------------------\n", 1)
bodies = {n: (HERE / f"sol_part{n}_body.py").read_text() for n in (2, 3, 4) if (HERE / f"sol_part{n}_body.py").exists()}
mains = {n: (HERE / f"main_part{n}.py").read_text() for n in (2, 3, 4) if (HERE / f"main_part{n}.py").exists()}
heads = {
    2: "# Part 2: Analytics.\n# Research's reference solution to part 1 is below. Write ratios, peer_table and quality_review to Tobias's\n# specification; the briefing has research's definitions.\n",
    3: "# Part 3: Valuation.\n# Research's reference solutions to parts 1 and 2 are below. Write cost_of_capital, forecast and value_company\n# to Tobias's specification; the house rules are in the brief.\n",
    4: "# Part 4: The pack.\n# Research's reference solutions to parts 1 to 3 are below. Write analysis_pack, build_packs, your tests and\n# FINDINGS to Tobias's specification.\n",
}
for n in (2, 3, 4):
    if n not in bodies:
        continue
    earlier = ref1 + "".join("\n\n" + bodies[k] for k in range(2, n))
    (HERE / f"starter_part{n}.py").write_text(heads[n] + "\n" + earlier.rstrip() + "\n")
    (HERE / f"solution_part{n}.py").write_text(heads[n] + "\n" + earlier.rstrip() + "\n\n\n" + bodies[n].rstrip() + "\n\n\n" + mains.get(n, "").rstrip() + "\n")
    print("composed", n)
