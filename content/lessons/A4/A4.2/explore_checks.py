import hashlib

from qcheck import check, expect

ORIGINAL_FEE_FILE = "ANNUAL_RATE = 0.0075\n"


def _sha1(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


@check("fee_file changed and its new id printed")
def e1(s):
    fee_file = s.var("fee_file")
    expect.true(isinstance(fee_file, str), "`fee_file` should still be a string")
    expect.true(fee_file != ORIGINAL_FEE_FILE, "change one character of `fee_file` and run again")
    expect.true(_sha1(fee_file) in s.stdout, "print the id of the changed file with `object_id(fee_file)`")


@check("fees.py staged, report.py left in the working tree")
def e2(s):
    head, index, working = s.var("head"), s.var("index"), s.var("working")
    for name, value in (("head", head), ("index", index), ("working", working)):
        expect.true(isinstance(value, dict), f"`{name}` should still be a dict of path to text")
    expect.true(
        "fees.py" in index and index["fees.py"] == working.get("fees.py") and index["fees.py"] != head.get("fees.py"),
        'copy the working version of fees.py into the staging area: index["fees.py"] = working["fees.py"]',
    )
    expect.true(index.get("report.py") == head.get("report.py"), "stage `fees.py` only; leave `report.py` unstaged")
    expect.equal(s.var("staged"), ["fees.py"], what="staged")
    expect.equal(s.var("unstaged"), ["report.py"], what="unstaged")


@check("main moved back to c2 while c3 stays in the store")
def e3(s):
    branches, commits = s.var("branches"), s.var("commits")
    expect.true(isinstance(branches, dict) and isinstance(commits, dict), "`branches` and `commits` should still be dicts")
    expect.equal(branches.get("main"), "c2", what='branches["main"]')
    expect.true("c3" in commits, "leave c3 in `commits`: a reset moves the name and deletes nothing")
    expect.true("c2 " in s.stdout and "c3 " not in s.stdout, "move the name before the loop, so that the log is walked from c2")
