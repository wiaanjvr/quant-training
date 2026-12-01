import hashlib


def _sha1(text):
    """SHA-1 of some text, as 40 hexadecimal characters."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def merge_files(base, ours, theirs):
    """Three-way merge of whole files.

    Each argument is a snapshot (path -> text). Returns the merged snapshot and the sorted list of paths
    that were changed differently on the two sides. An absent file is None, so adding, deleting and
    editing a file are all the same kind of change.
    """
    merged = {}
    conflicts = []
    for path in sorted(set(base) | set(ours) | set(theirs)):
        original, mine, yours = base.get(path), ours.get(path), theirs.get(path)
        if mine == yours or yours == original:
            chosen = mine                  # the sides agree, or only our side changed the file
        elif mine == original:
            chosen = yours                 # only their side changed it
        else:
            conflicts.append(path)         # both changed it, in different ways
            continue
        if chosen is not None:
            merged[path] = chosen
    return merged, conflicts


class Repository:
    """A miniature version-control repository: commits, branches, merges and reverts."""

    def __init__(self):
        self._commits = {}                 # commit id -> {"files", "message", "parents"}
        self._branches = {"main": None}    # branch name -> id of its tip commit (None before the first)
        self._current = "main"

    # ---- adding commits and moving names ------------------------------------------
    def _record(self, files, message, parents):
        """Store a commit, point the current branch at it, and return its id."""
        lines = [f"{_sha1(content)} {path}" for path, content in sorted(files.items())]
        lines += [f"parent {parent}" for parent in parents]
        commit_id = _sha1("\n".join(lines + ["", message]))
        self._commits[commit_id] = {"files": dict(files), "message": message, "parents": list(parents)}
        self._branches[self._current] = commit_id
        return commit_id

    def commit(self, files, message):
        """Record `files` as a new commit on the current branch and return its id."""
        tip = self._branches[self._current]
        return self._record(files, message, [] if tip is None else [tip])

    def branch(self, name):
        """Create a branch at the current commit, without switching to it."""
        if name in self._branches:
            raise ValueError(f"a branch called {name} already exists")
        self._branches[name] = self._branches[self._current]

    def switch(self, name):
        """Make `name` the current branch."""
        if name not in self._branches:
            raise ValueError(f"no branch called {name}")
        self._current = name

    # ---- reading history ------------------------------------------------------------
    def files(self):
        """A copy of the snapshot at the tip of the current branch ({} before the first commit)."""
        tip = self._branches[self._current]
        return dict(self._commits[tip]["files"]) if tip is not None else {}

    def log(self):
        """The current branch's history, newest first, following first parents."""
        entries = []
        commit_id = self._branches[self._current]
        while commit_id is not None:
            record = self._commits[commit_id]
            entries.append({"id": commit_id, "message": record["message"], "parents": list(record["parents"])})
            commit_id = record["parents"][0] if record["parents"] else None
        return entries

    def _reachable(self, commit_id):
        """Every commit in the history of `commit_id`, itself included, following all parents."""
        seen = set()
        pending = [] if commit_id is None else [commit_id]
        while pending:
            current = pending.pop()
            if current not in seen:
                seen.add(current)
                pending.extend(self._commits[current]["parents"])
        return seen

    def _merge_base(self, ours, theirs):
        """The most recent commit that both histories contain."""
        shared = self._reachable(ours) & self._reachable(theirs)
        for candidate in shared:
            # the best common ancestor is the shared commit that no other shared commit descends from
            if not any(candidate != other and candidate in self._reachable(other) for other in shared):
                return candidate
        return None

    # ---- combining and undoing ------------------------------------------------------
    def merge(self, name):
        """Merge branch `name` into the current branch. Returns {"outcome": ..., "conflicts": [...]}."""
        if name not in self._branches:
            raise ValueError(f"no branch called {name}")
        ours, theirs = self._branches[self._current], self._branches[name]
        if theirs is None or theirs in self._reachable(ours):
            return {"outcome": "up to date", "conflicts": []}
        if ours is None or ours in self._reachable(theirs):
            self._branches[self._current] = theirs          # slide the name forward: no new commit
            return {"outcome": "fast-forward", "conflicts": []}
        base = self._merge_base(ours, theirs)
        base_files = self._commits[base]["files"] if base is not None else {}
        merged, conflicts = merge_files(base_files, self._commits[ours]["files"], self._commits[theirs]["files"])
        if conflicts:
            return {"outcome": "conflict", "conflicts": conflicts}     # nothing has been changed
        self._record(merged, f"Merge {name}", [ours, theirs])
        return {"outcome": "merged", "conflicts": []}

    def revert(self, commit_id):
        """Add a commit that undoes what `commit_id` changed relative to its first parent."""
        if commit_id not in self._commits:
            raise ValueError(f"no commit with the id {commit_id}")
        record = self._commits[commit_id]
        before = self._commits[record["parents"][0]]["files"] if record["parents"] else {}
        files = self.files()
        for path in set(before) | set(record["files"]):
            if before.get(path) == record["files"].get(path):
                continue                                    # this commit did not touch the file
            if path in before:
                files[path] = before[path]
            else:
                files.pop(path, None)                       # the commit added it: take it away again
        return self.commit(files, "Revert: " + record["message"])
