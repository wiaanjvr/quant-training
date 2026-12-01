import hashlib
from pathlib import Path


def delivery_problems(folder, signed_off):
    """Every way the files in `folder` differ from what Compliance signed off, as sorted text lines."""
    present = {path.name: path for path in Path(folder).iterdir() if path.is_file()}
    problems = []
    for name, approved in signed_off.items():
        if name not in present:
            problems.append(f"{name}: missing")
        elif hashlib.sha256(present[name].read_bytes()).hexdigest() != approved:
            problems.append(f"{name}: changed")
    for name in present:
        if name not in signed_off:
            problems.append(f"{name}: not signed off")
    return sorted(problems)
