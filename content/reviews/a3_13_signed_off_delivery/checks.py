import hashlib
from pathlib import Path

from qcheck import check, expect

STATEMENTS = {
    "okafor_trust_2026-11.csv": "account,value_gbp\nACC0001,40080000.00\n",
    "adeyemi_2026-11.csv": "account,value_gbp\nACC0003,2150000.00\n",
    "lindqvist_2026-11.csv": "account,value_gbp\nACC0007,875000.50\n",
}


def deliver(folder):
    """Write the approved statements into `folder` and return the sign-off for them."""
    Path(folder).mkdir(exist_ok=True)
    for name, text in STATEMENTS.items():
        Path(folder, name).write_bytes(text.encode("utf-8"))
    return {name: hashlib.sha256(text.encode("utf-8")).hexdigest() for name, text in STATEMENTS.items()}


@check("A delivery exactly as approved has no problems", concept="se.reproducibility")
def clean(s):
    signed = deliver("delivery_clean")
    result = s.call("delivery_problems", "delivery_clean", signed)
    expect.equal(result, [], what='delivery_problems("delivery_clean", signed_off)')


@check(
    "Missing, changed and unexpected files are each reported, sorted",
    concept="se.reproducibility",
    feedback="Check every approved name against the folder (missing, or changed) and every file in the "
    "folder against the approvals (not signed off), word the lines exactly as specified, and sort the list.",
)
def problems(s):
    signed = deliver("delivery_messy")
    Path("delivery_messy/adeyemi_2026-11.csv").unlink()
    Path("delivery_messy/okafor_trust_2026-11.csv").write_text("account,value_gbp\nACC0001,40080000.01\n", encoding="utf-8")
    Path("delivery_messy/cover_note.txt").write_text("Statements for November.\n", encoding="utf-8")
    result = s.call("delivery_problems", "delivery_messy", signed)
    expect.equal(
        result,
        ["adeyemi_2026-11.csv: missing", "cover_note.txt: not signed off", "okafor_trust_2026-11.csv: changed"],
        what='delivery_problems("delivery_messy", signed_off)',
    )


@check(
    "A file re-saved with Windows line endings is changed, and no file is altered by the check",
    category="edge",
    concept="se.reproducibility",
    feedback="Fingerprint the bytes (`read_bytes()`, or `open(path, \"rb\")`), not text read with "
    "`read_text()`, which hides the difference between `\\r\\n` and `\\n`. And open the files only for reading.",
)
def line_endings(s):
    signed = deliver("delivery_windows")
    path = Path("delivery_windows/lindqvist_2026-11.csv")
    path.write_bytes(STATEMENTS["lindqvist_2026-11.csv"].replace("\n", "\r\n").encode("utf-8"))
    before = {p.name: p.read_bytes() for p in Path("delivery_windows").iterdir()}
    result = s.call("delivery_problems", "delivery_windows", signed)
    expect.equal(result, ["lindqvist_2026-11.csv: changed"], what='delivery_problems("delivery_windows", signed_off)')
    after = {p.name: p.read_bytes() for p in Path("delivery_windows").iterdir()}
    expect.true(before == after, "`delivery_problems` changed a file in the delivery.")
