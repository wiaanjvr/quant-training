"""Every figure quoted in C5.1 to C5.5's Explore insights: runs each lesson's explore.py as shipped and with the
change each experiment asks for, in a scratch copy of the workspace, and prints the output. Run with the sandbox
interpreter: python explore_figures.py <scratch folder>."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

from c5_common import D, ROOT

work = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/c5a_explore")
work.mkdir(parents=True, exist_ok=True)
for f in ["finance/fund_prices.csv", "market/regimes.csv", "market/securities.csv", "market/prices.csv",
          "market/fx_rates.csv", "market/fundamentals.csv"]:
    shutil.copy(D / f, work)
shutil.copy(ROOT / "content/lessons/C5/C5.1/files/capital_market_assumptions.csv", work)
VARIANTS = {
    "C5.1": [None, (r"^delta = 4.0 ", "delta = 1000.0"), (r"^long_only = True ", "long_only = False"),
             (r"^max_vol = 0.08 ", "max_vol = 0.04")],
    "C5.2": [None, (r"^shift = \{\} ", 'shift = {"HAEF": 0.0165}'),
             (r"^funds = .*", 'funds = ["MWEI", "MWEF", "HAEF", "SGBE", "KGLD"]\nshift = {"MWEF": 0.004}'),
             (r"^long_only = True", "long_only = False")],
    "C5.3": [None, (r"^weights = .*", 'weights = {"MWEI": 1/3, "SGBE": 1/3, "KGLD": 1/3}'),
             (r"^use_stress = False ", "use_stress = True"),
             (r"^weights = .*", 'weights = {"MWEI": 0.1903, "SGBE": 0.6538, "KGLD": 0.1560}\nuse_stress = True')],
    "C5.4": [None, (r"^mandate = .*", 'mandate = {"max_position": 0.15, "exclude": ["AVP", "CDG"], "max_sector": 0.25, "beta": (0.92, 1.05)}'),
             (r"^mandate = .*", 'mandate = {"max_position": 0.15, "exclude": [], "max_sector": 0.25, "beta": (0.95, 1.05)}'),
             (r"^mandate = .*", 'mandate = {"max_position": 0.10, "exclude": ["AVP", "CDG"], "max_sector": 0.25, "beta": (0.95, 1.05)}')],
    "C5.5": [None, (r"^confidence = 0.6", "confidence = 1.0"), (r"^confidence = 0.6", "confidence = 0.2"),
             (r"^tau = 0.05", "tau = 0.5")],
}
for lesson, variants in VARIANTS.items():
    source = (ROOT / f"content/lessons/C5/{lesson}/explore.py").read_text()
    for v in variants:
        code = source if v is None else re.sub(v[0], v[1], source, count=1, flags=re.MULTILINE)
        if lesson == "C5.3" and v and "use_stress = True" in v[1] and "weights" in v[1]:
            code = re.sub(r"^use_stress = False .*$", "", code, count=1, flags=re.MULTILINE)
        (work / "variant.py").write_text(code)
        out = subprocess.run([sys.executable, "variant.py"], cwd=work, capture_output=True, text=True)
        print(f"== {lesson} {'as shipped' if v is None else v[1].splitlines()[0]}\n{out.stdout.strip()}")
# C5.3 e2 and C5.5 e4: the numbers the experiments ask the player to create
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
nav = pd.read_csv(work / "fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
S = nav[["MWEI", "SGBE", "KGLD"]].pct_change().iloc[1:].cov().to_numpy() * 252
w = np.array([0.6, 0.4, 0.0])
print("C5.3 e2 mrc_mwei", (S @ w)[0] / np.sqrt(w @ S @ w), "contribution", 0.6 * (S @ w)[0] / np.sqrt(w @ S @ w))
