"""Assemble each CAP02 part's checks.py from checks_common.py and checks_partN.py, and install solutions/starters."""
import hashlib, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
LESSON = Path("/Users/wiaanjvr/Documents/quant-training/content/lessons/CAP/CAP02")
sha = hashlib.sha256((HERE / "delivery" / "manifest.json").read_bytes()).hexdigest()
common = (HERE / "checks_common.py").read_text()
for n in (1, 2, 3, 4):
    part = HERE / f"checks_part{n}.py"
    if not part.exists():
        continue
    text = ('"""CAP02 part %d checks. Assembled from the author\'s checks_common.py and checks_part%d.py."""\n' % (n, n)
            + common + f'\nMANIFEST_SHA256 = "{sha}"\n\n' + part.read_text())
    (LESSON / f"part{n}" / "checks.py").write_text(text)
    for name in ("solution", "starter"):
        src = HERE / f"{name}_part{n}.py"
        if src.exists():
            shutil.copy(src, LESSON / f"part{n}" / f"{name}.py")
    print("assembled part", n)
