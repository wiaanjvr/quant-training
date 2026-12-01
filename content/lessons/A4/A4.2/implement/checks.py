import copy
import string

from qcheck import CheckFailed, check, expect, short

FEES_V1 = "ANNUAL_RATE = 0.0075\n"
FEES_V2 = "ANNUAL_RATE = 0.0085\n"
SCREENER = "MIN_MARKET_CAP = 2_000\nMAX_LEVERAGE = 3.0\n"
PROJECT = {"vh/fees.py": FEES_V1, "vh/screener.py": SCREENER}

CONTENT_ONLY = (
    "An id must be computed from the content and nothing else. Build one text from the snapshot, with the "
    "paths in sorted order, and hash it with `hashlib.sha1(text.encode(\"utf-8\")).hexdigest()`."
)
PARENTS_IN_ID = (
    "A commit's id is the hash of everything that defines the commit: the snapshot's id, the ids of its "
    "parents, the author, the date and the message. Leave one out and two different commits can share an id."
)


def run(s, name, label, *args, **kwargs):
    """Call the player's function on the objects given, without copying them: the store is filled in place."""
    function = s.fn(name)
    try:
        return function(*args, **kwargs)
    except CheckFailed:
        raise
    except Exception as exc:
        raise CheckFailed(f"`{label}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def is_id(value):
    return isinstance(value, str) and len(value) == 40 and all(c in string.hexdigits for c in value)


def snap(s, files, label):
    value = run(s, "snapshot_id", label, copy.deepcopy(files))
    expect.true(
        is_id(value),
        f"`{label}` should give 40 hexadecimal characters, but it gave {short(value)}. "
        "`hexdigest()` of a SHA-1 hash is exactly that.",
    )
    return value


def record(s, store, files, message, author, date, parents=()):
    """Commit through the player's function and return the new id."""
    label = f"commit(store, files, {message!r}, {author!r}, {date!r}, parents={list(parents)!r})"
    commit_id = run(s, "commit", label, store, files, message, author, date, parents=list(parents))
    expect.true(
        is_id(commit_id),
        f"`{label}` should return the new commit's id, 40 hexadecimal characters, but it returned {short(commit_id)}.",
    )
    expect.true(
        isinstance(store, dict) and commit_id in store,
        f"After `{label}` the store has no entry under the id that was returned. Record the commit with "
        "`store[commit_id] = {...}`.",
    )
    return commit_id


def walk(s, store, commit_id, label, names):
    """Call the player's log and return its entries, with the ids checked against the commits expected."""
    result = run(s, "log", label, store, commit_id)
    expect.is_type(result, list, what=label)
    for entry in result:
        expect.true(
            isinstance(entry, dict) and {"id", "author", "date", "message"} <= set(entry),
            f'Every entry of `{label}` should be a dict with the keys "id", "author", "date" and "message", '
            f"but one entry is {short(entry)}.",
        )
    known = {commit: name for name, commit in names.items()}
    found = [known.get(entry["id"], "a commit that should not be listed") for entry in result]
    expect.equal(found, list(names), what=f"the commits listed by {label}, newest first")
    return result


def three_commits(s, first_message="Add the fee schedule"):
    store = {}
    first = record(s, store, {"vh/fees.py": FEES_V1}, first_message, "dev", "2026-03-02")
    second = record(s, store, dict(PROJECT), "Add the screener", "tobias", "2026-03-05", [first])
    third = record(
        s, store, {"vh/fees.py": FEES_V2, "vh/screener.py": SCREENER}, "Raise the annual rate", "dev", "2026-03-09", [second]
    )
    return store, [first, second, third]


@check("snapshot_id gives 40 hexadecimal characters, and the same snapshot always gives the same id",
       concept="se.git_basics", feedback=CONTENT_ONLY)
def id_shape(s):
    first = snap(s, PROJECT, "snapshot_id(files)")
    second = snap(s, copy.deepcopy(PROJECT), "snapshot_id(files)")
    expect.true(
        first == second,
        f"`snapshot_id` gave two different ids for the same two files: {first[:10]}... and {second[:10]}... "
        "Nothing but the content may go into the hash: no counter, no time, no `id()`.",
    )


@check("The order in which the dict was built does not change the id", category="edge",
       concept="se.git_basics", feedback=CONTENT_ONLY)
def id_order(s):
    forwards = {"vh/fees.py": FEES_V1, "vh/screener.py": SCREENER, "README.md": "Screener\n"}
    backwards = {"README.md": "Screener\n", "vh/screener.py": SCREENER, "vh/fees.py": FEES_V1}
    expect.true(
        snap(s, forwards, "snapshot_id(files)") == snap(s, backwards, "snapshot_id(files)"),
        "The same three files gave two different ids when the dict was built in a different order. A dict "
        "remembers insertion order, so put the paths into a fixed order, such as `sorted`, before hashing.",
    )


@check("One changed character, or one renamed file, changes the id", concept="se.git_basics", feedback=CONTENT_ONLY)
def id_sensitive(s):
    original = snap(s, PROJECT, "snapshot_id(files)")
    edited = snap(s, {"vh/fees.py": FEES_V2, "vh/screener.py": SCREENER}, "snapshot_id(files)")
    renamed = snap(s, {"vh/fee_schedule.py": FEES_V1, "vh/screener.py": SCREENER}, "snapshot_id(files)")
    expect.true(original != edited, "Changing the rate in `vh/fees.py` from 0.0075 to 0.0085 left the id unchanged. Every file's content must reach the hash.")
    expect.true(original != renamed, "Renaming `vh/fees.py` to `vh/fee_schedule.py` left the id unchanged. The paths are part of a snapshot, as well as the contents.")


@check("commit stores the record under the id it returns", concept="se.git_basics")
def commit_record(s):
    store = {}
    files = dict(PROJECT)
    commit_id = record(s, store, files, "Add the screener", "tobias", "2026-03-05")
    entry = store[commit_id]
    expect.is_type(entry, dict, what="store[commit_id]")
    wanted = ["snapshot", "files", "message", "author", "date", "parents"]
    missing = [key for key in wanted if key not in entry]
    expect.true(not missing, f"`store[commit_id]` is missing the key(s) {missing}. It should have {wanted}.")
    expect.equal(entry["snapshot"], snap(s, PROJECT, "snapshot_id(files)"), what='store[commit_id]["snapshot"]')
    expect.equal(entry["files"], PROJECT, what='store[commit_id]["files"]')
    expect.equal(entry["message"], "Add the screener", what='store[commit_id]["message"]')
    expect.equal(entry["author"], "tobias", what='store[commit_id]["author"]')
    expect.equal(entry["date"], "2026-03-05", what='store[commit_id]["date"]')
    expect.equal(entry["parents"], [], what='store[commit_id]["parents"]')
    expect.equal(len(store), 1, what="len(store) after one commit")
    child = record(s, store, {"vh/fees.py": FEES_V2}, "Raise the annual rate", "dev", "2026-03-09", [commit_id])
    expect.equal(store[child]["parents"], [commit_id], what='store[child]["parents"]')


@check(
    "History keeps its own copy of the files",
    category="edge",
    concept="se.git_basics",
    feedback="Storing the caller's dict itself means that history and the caller share one object. Store a "
    "copy, such as `dict(files)`, and leave the dict you were given as you found it.",
)
def commit_copy(s):
    store = {}
    files = dict(PROJECT)
    commit_id = record(s, store, files, "Add the screener", "tobias", "2026-03-05")
    expect.true(files == PROJECT, "`commit` changed the dict of files it was given.")
    files["vh/fees.py"] = FEES_V2
    files["notes.txt"] = "edited after the commit\n"
    expect.true(
        store[commit_id]["files"] == PROJECT,
        "After the commit I changed my own dict of files, and the files stored in history changed with it.",
    )


@check("The commit id changes with the message, the author, the date and the parent, and repeats for an identical commit",
       concept="se.git_basics", feedback=PARENTS_IN_ID)
def commit_id_depends(s):
    store = {}
    root = record(s, store, {"vh/fees.py": FEES_V1}, "Add the fee schedule", "dev", "2026-03-02")
    other_root = record(s, store, {"vh/fees.py": FEES_V1}, "Add the fee schedule", "dev", "2026-03-03")
    expect.true(root != other_root, "Two commits that differ only in their date were given the same id.")
    base = record(s, store, PROJECT, "Add the screener", "tobias", "2026-03-05", [root])
    again = record(s, store, PROJECT, "Add the screener", "tobias", "2026-03-05", [root])
    expect.true(base == again, "Recording exactly the same commit twice gave two different ids. The id must come from the commit's content alone.")
    variants = {
        "message": record(s, store, PROJECT, "Add the screener and its rules", "tobias", "2026-03-05", [root]),
        "author": record(s, store, PROJECT, "Add the screener", "dev", "2026-03-05", [root]),
        "parent": record(s, store, PROJECT, "Add the screener", "tobias", "2026-03-05", [other_root]),
        "snapshot": record(s, store, {"vh/fees.py": FEES_V2, "vh/screener.py": SCREENER}, "Add the screener", "tobias", "2026-03-05", [root]),
    }
    for changed, commit_id in variants.items():
        expect.true(commit_id != base, f"Two commits that differ only in their {changed} were given the same id.")


@check("log lists the history newest first", concept="se.git_undo",
       feedback="Start at the commit you were given, record it, then move to its first parent. Stop when a commit has no parents.")
def log_walk(s):
    store, (first, second, third) = three_commits(s)
    result = walk(s, store, third, "log(store, third)", {"third": third, "second": second, "first": first})
    expected = [
        ("dev", "2026-03-09", "Raise the annual rate"),
        ("tobias", "2026-03-05", "Add the screener"),
        ("dev", "2026-03-02", "Add the fee schedule"),
    ]
    for position, (entry, (author, date, message)) in enumerate(zip(result, expected)):
        expect.equal(entry["author"], author, what=f'log(store, third)[{position}]["author"]')
        expect.equal(entry["date"], date, what=f'log(store, third)[{position}]["date"]')
        expect.equal(entry["message"], message, what=f'log(store, third)[{position}]["message"]')
    walk(s, store, second, "log(store, second)", {"second": second, "first": first})


@check("The first commit has a log of one entry; a blank message or an unknown parent is refused", category="edge",
       concept="se.git_basics",
       feedback="Check the message and the parents before anything is written to the store, so that a refused commit leaves no trace.")
def rejects(s):
    store, (first, _second, _third) = three_commits(s)
    walk(s, store, first, "log(store, first)", {"first": first})
    before = copy.deepcopy(store)
    commit_function = s.fn("commit")
    expect.raises(ValueError, commit_function, store, {"vh/fees.py": FEES_V2}, "   ", "dev", "2026-03-10", [first],
                  what="commit(store, files, '   ', 'dev', '2026-03-10', parents=[first])")
    expect.raises(ValueError, commit_function, store, {"vh/fees.py": FEES_V2}, "", "dev", "2026-03-10",
                  what="commit(store, files, '', 'dev', '2026-03-10')")
    expect.raises(ValueError, commit_function, store, {"vh/fees.py": FEES_V2}, "Raise the rate", "dev", "2026-03-10", ["0" * 40],
                  what="commit(store, files, 'Raise the rate', 'dev', '2026-03-10', parents=['000...0'])")
    expect.true(store == before, "A commit that was refused still changed the store. Validate first, then record.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.git_basics",
    feedback="A hidden case moves a few characters between a file's name and its content, or between one "
    "file and the next, and expects a different id each time. If you join paths and contents into one long "
    "string, text can slide across the joins without changing it. Hash each file's content on its own "
    "first, or separate the parts with something that cannot appear inside them.",
)
def boundaries(s):
    groups = [
        [{"a": "bc"}, {"ab": "c"}, {"abc": ""}],
        [{"fees.py": "", "notes.txt": "RATE"}, {"fees.py": "RATE", "notes.txt": ""}],
        [{"a.py": "x\n", "b.py": "y\n"}, {"a.py": "x\nb.py", "c.py": "y\n"}],
        [{"vh/fees.py": FEES_V1}, {"vh/fees.py": FEES_V1, "vh/__init__.py": ""}, {}],
    ]
    for group in groups:
        ids = [snap(s, files, "snapshot_id(files)") for files in group]
        expect.true(len(set(ids)) == len(ids), "Two different snapshots were given the same id.")


@check(
    "Hidden check",
    hidden=True,
    concept="se.git_basics",
    feedback="A hidden case rebuilds a history with one early commit altered and expects every later id to "
    "be different, and walks a history that contains a commit with two parents. A commit's id must be "
    "computed from its parents' ids as well as from its own content, and `log` follows the first parent only.",
)
def tamper(s):
    _store, honest = three_commits(s)
    _other, altered = three_commits(s, first_message="Add the fee schedule (rate corrected)")
    for position, (left, right) in enumerate(zip(honest, altered), start=1):
        expect.true(left != right, f"Commit {position} kept its id after an earlier commit was altered.")
    store, (first, second, third) = three_commits(s)
    side = record(s, store, {"vh/fees.py": FEES_V1, "vh/report.py": "TITLE = 'Shortlist'\n"}, "Add the report", "tobias", "2026-03-06", [first])
    merged = record(
        s, store, {"vh/fees.py": FEES_V2, "vh/screener.py": SCREENER, "vh/report.py": "TITLE = 'Shortlist'\n"},
        "Merge the report", "tobias", "2026-03-10", [third, side],
    )
    expect.equal(store[merged]["parents"], [third, side], what='store[merged]["parents"]')
    walk(s, store, merged, "log(store, merged)", {"merged": merged, "third": third, "second": second, "first": first})
