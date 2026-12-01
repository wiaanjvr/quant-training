import copy

from qcheck import CheckFailed, check, expect

LIMIT = "limits/marchetti.txt"
OKAFOR = "limits/okafor.txt"

# A small history of the risk limits, oldest first. Ids are short here; real ones are 40 characters.
STORE = {
    "a1f3": {
        "files": {OKAFOR: "max_equity = 0.70\n"},
        "author": "ingrid", "date": "2026-01-12", "message": "Record the Okafor limits", "parents": [],
    },
    "b7c2": {
        "files": {OKAFOR: "max_equity = 0.70\n", LIMIT: "max_equity = 0.60\n"},
        "author": "ingrid", "date": "2026-02-02", "message": "Record the Marchetti limits", "parents": ["a1f3"],
    },
    "c9d0": {
        "files": {OKAFOR: "max_equity = 0.70\n", LIMIT: "max_equity = 0.65\n"},
        "author": "naledi", "date": "2026-03-17", "message": "Raise the Marchetti equity limit", "parents": ["b7c2"],
    },
    "d4e8": {
        "files": {OKAFOR: "max_equity = 0.70\nmax_single_name = 0.10\n", LIMIT: "max_equity = 0.65\n"},
        "author": "ingrid", "date": "2026-03-20", "message": "Add a single-name limit for Okafor", "parents": ["c9d0"],
    },
    "e5a1": {
        "files": {LIMIT: "max_equity = 0.65\n"},
        "author": "dev", "date": "2026-04-01", "message": "Close the Okafor mandate file", "parents": ["d4e8"],
    },
}

COMPARE = (
    "Compare the file's content in each commit with its content in that commit's first parent, using "
    "`.get(path)` so that an absent file is `None`. The first commit you meet where the two differ is the answer."
)


def ask(s, commit_id, path, wanted):
    """Call last_change on a copy of the store and compare, with a label short enough to read."""
    label = f"last_change(store, {commit_id!r}, {path!r})"
    function = s.fn("last_change")
    try:
        actual = function(copy.deepcopy(STORE), commit_id, path)
    except Exception as exc:
        raise CheckFailed(f"`{label}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.equal(actual, wanted, what=label)



@check("The newest commit that changed the file is found, and later commits that left it alone are skipped",
       concept="se.git_undo", feedback=COMPARE)
def skips_untouched(s):
    ask(s, "e5a1", LIMIT,
        {"id": "c9d0", "author": "naledi", "date": "2026-03-17", "message": "Raise the Marchetti equity limit"})


@check("The answer depends on where the walk starts", concept="se.git_basics", feedback=COMPARE)
def from_earlier_commit(s):
    ask(s, "b7c2", LIMIT,
        {"id": "b7c2", "author": "ingrid", "date": "2026-02-02", "message": "Record the Marchetti limits"})


@check("A file added in the very first commit was changed there", category="edge", concept="se.git_basics",
       feedback="The first commit has no parent. Compare it with an empty snapshot, so that every file in it counts as added.")
def added_in_root(s):
    ask(s, "c9d0", OKAFOR,
        {"id": "a1f3", "author": "ingrid", "date": "2026-01-12", "message": "Record the Okafor limits"})


@check("A commit that deleted the file has changed it", category="edge", concept="se.git_undo", feedback=COMPARE)
def deletion_counts(s):
    ask(s, "e5a1", OKAFOR,
        {"id": "e5a1", "author": "dev", "date": "2026-04-01", "message": "Close the Okafor mandate file"})


@check("A path that was never in the history gives None", category="edge", concept="se.git_undo",
       feedback="When the walk runs out of commits without finding a change, return `None`. A missing file must not raise a `KeyError`.")
def never_existed(s):
    ask(s, "e5a1", "limits/lindqvist.txt", None)
    ask(s, "a1f3", LIMIT, None)


@check("The store is read, not changed", category="quality", concept="se.git_basics",
       feedback="History is evidence. A function that inspects it must leave it exactly as it found it.")
def read_only(s):
    store = copy.deepcopy(STORE)
    function = s.fn("last_change")
    try:
        result = function(store, "d4e8", OKAFOR)
    except Exception as exc:
        raise CheckFailed(
            f'`last_change(store, "d4e8", "limits/okafor.txt")` raised {type(exc).__name__}: {exc}', raised=type(exc).__name__
        ) from None
    expect.true(store == STORE, "`last_change` changed the store it was given.")
    expect.equal(
        result,
        {"id": "d4e8", "author": "ingrid", "date": "2026-03-20", "message": "Add a single-name limit for Okafor"},
        what='last_change(store, "d4e8", "limits/okafor.txt")',
    )
