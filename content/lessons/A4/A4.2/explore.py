# Explore: a small model of what Git keeps. Change values, run, read the output.
# Nothing here is graded.
import hashlib


def object_id(text):
    """The SHA-1 of some text: 40 hexadecimal characters."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


# --- 1. An id is computed from content ---------------------------------------------
fee_file = "ANNUAL_RATE = 0.0075\n"
print("id of the fee file:", object_id(fee_file))

# --- 2. Three copies of a project: last commit, staging area, working tree ---------
head = {"fees.py": "ANNUAL_RATE = 0.0075\n", "report.py": "TITLE = 'Fees'\n"}
index = dict(head)          # the staging area starts as a copy of the last commit
working = {"fees.py": "ANNUAL_RATE = 0.0085\n", "report.py": "TITLE = 'Fee statement'\n"}

staged = sorted(path for path in index if index[path] != head.get(path))
unstaged = sorted(path for path in working if working[path] != index.get(path))
print("Changes to be committed:      ", staged)
print("Changes not staged for commit:", unstaged)

# --- 3. History: each commit names its parent; a branch is a name for one commit ---
commits = {
    "c1": {"parent": None, "message": "Add the fee schedule"},
    "c2": {"parent": "c1", "message": "Raise the minimum fee"},
    "c3": {"parent": "c2", "message": "Change the annual rate to 0.85%"},
}
branches = {"main": "c3"}

print("Log of main:")
commit_id = branches["main"]
while commit_id is not None:
    print(" ", commit_id, commits[commit_id]["message"])
    commit_id = commits[commit_id]["parent"]
