import hashlib


def _sha1(text):
    """SHA-1 of some text, as 40 hexadecimal characters."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def snapshot_id(files):
    """Id of a snapshot (a dict of path -> text). It depends only on the paths and their contents."""
    # Hashing each content first means a path can never run into the text beside it.
    lines = [f"{_sha1(content)} {path}" for path, content in sorted(files.items())]
    return _sha1("\n".join(lines))


def commit(store, files, message, author, date, parents=()):
    """Record a commit in `store` and return its id.

    The id is the hash of the snapshot id, the parent ids, the author, the date and the message, so no
    part of a commit, or of the history behind it, can change without the id changing.
    """
    if not message.strip():
        raise ValueError("a commit needs a message that says why the change was made")
    for parent in parents:
        if parent not in store:
            raise ValueError(f"unknown parent commit: {parent}")
    snapshot = snapshot_id(files)
    lines = [f"snapshot {snapshot}"]
    lines += [f"parent {parent}" for parent in parents]
    lines += [f"author {author}", f"date {date}", "", message]
    commit_id = _sha1("\n".join(lines))
    store[commit_id] = {
        "snapshot": snapshot,
        "files": dict(files),
        "message": message,
        "author": author,
        "date": date,
        "parents": list(parents),
    }
    return commit_id


def log(store, commit_id):
    """History that ends at `commit_id`, newest first, following first parents: a list of dicts."""
    entries = []
    while commit_id is not None:
        record = store[commit_id]
        entries.append(
            {"id": commit_id, "author": record["author"], "date": record["date"], "message": record["message"]}
        )
        commit_id = record["parents"][0] if record["parents"] else None
    return entries


# Scratch area: the first three commits of the screener.
history = {}
first = commit(history, {"screener.py": "MIN_MARKET_CAP = 2_000\n"}, "Add the screener", "tobias", "2026-03-02")
second = commit(
    history,
    {"screener.py": "MIN_MARKET_CAP = 2_000\nMAX_LEVERAGE = 3.0\n"},
    "Add the leverage rule",
    "tobias",
    "2026-03-05",
    parents=[first],
)
for entry in log(history, second):
    print(entry["id"][:7], entry["date"], entry["author"], entry["message"])
