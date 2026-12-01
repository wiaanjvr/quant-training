import copy

from qcheck import CheckFailed, check, expect, short

LEVERAGE_V1 = "MAX_LEVERAGE = 3.0\n"
LEVERAGE_TOBIAS = "MAX_LEVERAGE = 2.5\n"
LEVERAGE_DEV = "MAX_LEVERAGE = 3.0  # net debt / EBITDA\n"
REPORT_V1 = "TITLE = 'Shortlist'\n"
REPORT_DEV = "TITLE = 'Committee shortlist'\n"
README = "Screener\n"
APPROVED = {"screener.py": LEVERAGE_V1, "report.py": REPORT_V1, "README.md": README}

OUTCOMES = ("up to date", "fast-forward", "merged", "conflict")
REACH = (
    "Decide which case applies from what each tip can reach by following parents. If the other tip is "
    "already in the current branch's history there is nothing to do. If the current tip is in the other "
    "branch's history, the name only has to move. Otherwise both have moved, and the files are compared "
    "with the most recent commit that both histories contain."
)


def new_repo(s):
    if not s.has("Repository"):
        raise CheckFailed(
            "I could not find a class called `Repository`. Define it with `class Repository:` at the top "
            "level of your file."
        )
    factory = s.fn("Repository")
    try:
        return factory()
    except Exception as exc:
        raise CheckFailed(f"`Repository()` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def do(repo, method, *args):
    """Call a method of the player's repository, turning any error into a readable failure."""
    label = f"repo.{method}({', '.join(short(arg) for arg in args)})"
    if not callable(getattr(repo, method, None)):
        raise CheckFailed(f"Your `Repository` has no method called `{method}`.")
    try:
        return getattr(repo, method)(*copy.deepcopy(args))
    except CheckFailed:
        raise
    except Exception as exc:
        raise CheckFailed(f"`{label}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def refuses(repo, method, *args):
    label = f"repo.{method}({', '.join(short(arg) for arg in args)})"
    expect.raises(ValueError, getattr(repo, method), *args, what=label)


def history(repo, what="repo.log()"):
    """The player's log, with its shape checked."""
    entries = do(repo, "log")
    expect.is_type(entries, list, what=what)
    for entry in entries:
        expect.true(
            isinstance(entry, dict) and {"id", "message", "parents"} <= set(entry),
            f'Every entry of `{what}` should be a dict with the keys "id", "message" and "parents", but one '
            f"entry is {short(entry)}.",
        )
    # extra keys are the player's business; only the three in the specification are compared
    return [{"id": entry["id"], "message": entry["message"], "parents": list(entry["parents"])} for entry in entries]


def messages(repo):
    return [entry["message"] for entry in history(repo)]


def merge(repo, name):
    result = do(repo, "merge", name)
    label = f"repo.merge({name!r})"
    expect.true(
        isinstance(result, dict) and "outcome" in result and "conflicts" in result,
        f'`{label}` should return a dict with the keys "outcome" and "conflicts", but it returned {short(result)}.',
    )
    expect.true(
        result["outcome"] in OUTCOMES,
        f'`{label}["outcome"]` should be one of {list(OUTCOMES)}, but it is {short(result["outcome"])}.',
    )
    return result


def two_lines(s, tobias_files, dev_files):
    """The approved version on main, Dev's work on a branch, Tobias's work on main. Leaves main current."""
    repo = new_repo(s)
    do(repo, "commit", APPROVED, "Version the committee approved")
    do(repo, "branch", "dev-report")
    do(repo, "switch", "dev-report")
    dev_tip = do(repo, "commit", dev_files, "Rewrite the report")
    do(repo, "switch", "main")
    tobias_tip = do(repo, "commit", tobias_files, "Correct the leverage rule")
    return repo, tobias_tip, dev_tip


@check("Commits are recorded on main, newest first, and files() gives the latest snapshot", concept="se.git_basics")
def records_history(s):
    repo = new_repo(s)
    expect.equal(do(repo, "files"), {}, what="repo.files() before the first commit")
    expect.equal(history(repo), [], what="repo.log() before the first commit")
    first = do(repo, "commit", APPROVED, "Version the committee approved")
    second = do(repo, "commit", {**APPROVED, "screener.py": LEVERAGE_TOBIAS}, "Correct the leverage rule")
    expect.true(
        isinstance(first, str) and isinstance(second, str) and first != second,
        f"`repo.commit(...)` should return a different string id for each commit, but two commits returned "
        f"{short(first)} and {short(second)}.",
    )
    expect.equal(
        history(repo),
        [
            {"id": second, "message": "Correct the leverage rule", "parents": [first]},
            {"id": first, "message": "Version the committee approved", "parents": []},
        ],
        what="repo.log() after two commits",
    )
    expect.equal(do(repo, "files"), {**APPROVED, "screener.py": LEVERAGE_TOBIAS}, what="repo.files() after two commits")


@check(
    "Work on a branch leaves main untouched, and branch() does not switch",
    concept="se.git_basics",
    feedback="A branch is a name for a commit. `branch` adds a name that points where the current one "
    "points. `commit` moves only the current branch's name, and `switch` changes which name is current.",
)
def branches_isolate(s):
    repo = new_repo(s)
    do(repo, "commit", APPROVED, "Version the committee approved")
    do(repo, "branch", "dev-report")
    do(repo, "commit", {**APPROVED, "screener.py": LEVERAGE_TOBIAS}, "Correct the leverage rule")
    expect.equal(messages(repo), ["Correct the leverage rule", "Version the committee approved"],
                 what="messages in repo.log() on main, after branch() and a commit")
    do(repo, "switch", "dev-report")
    expect.equal(messages(repo), ["Version the committee approved"], what="messages in repo.log() on dev-report")
    expect.equal(do(repo, "files"), APPROVED, what="repo.files() on dev-report")
    do(repo, "commit", {**APPROVED, "report.py": REPORT_DEV}, "Rewrite the report")
    do(repo, "switch", "main")
    expect.equal(do(repo, "files"), {**APPROVED, "screener.py": LEVERAGE_TOBIAS}, what="repo.files() back on main")
    expect.equal(messages(repo), ["Correct the leverage rule", "Version the committee approved"],
                 what="messages in repo.log() back on main")


@check("A branch that is simply ahead is merged by fast-forward: the name moves and no commit is made",
       concept="se.git_basics", feedback=REACH)
def fast_forward(s):
    repo = new_repo(s)
    do(repo, "commit", APPROVED, "Version the committee approved")
    do(repo, "branch", "dev-report")
    do(repo, "switch", "dev-report")
    do(repo, "commit", {**APPROVED, "report.py": REPORT_DEV}, "Rewrite the report")
    tip = do(repo, "commit", {**APPROVED, "report.py": REPORT_DEV, "README.md": "Screener and report\n"}, "Describe the report")
    do(repo, "switch", "main")
    result = merge(repo, "dev-report")
    expect.equal(result, {"outcome": "fast-forward", "conflicts": []}, what='repo.merge("dev-report")')
    log = history(repo)
    expect.equal(len(log), 3, what="len(repo.log()) on main after a fast-forward")
    expect.true(log[0]["id"] == tip, "After a fast-forward, the tip of main should be the very commit that was the tip of dev-report, not a new one.")
    expect.equal(do(repo, "files"), {**APPROVED, "report.py": REPORT_DEV, "README.md": "Screener and report\n"},
                 what="repo.files() on main after a fast-forward")


@check("Merging work that main already contains changes nothing; bad branch names are refused", category="edge",
       concept="se.git_basics", feedback=REACH)
def up_to_date(s):
    repo = new_repo(s)
    do(repo, "commit", APPROVED, "Version the committee approved")
    do(repo, "branch", "dev-report")
    tip = do(repo, "commit", {**APPROVED, "screener.py": LEVERAGE_TOBIAS}, "Correct the leverage rule")
    result = merge(repo, "dev-report")
    expect.equal(result, {"outcome": "up to date", "conflicts": []}, what='repo.merge("dev-report") when dev-report is behind main')
    log = history(repo)
    expect.true(len(log) == 2 and log[0]["id"] == tip, "A merge that is up to date must leave main exactly where it was.")
    refuses(repo, "branch", "dev-report")
    refuses(repo, "switch", "tobias-fix")
    refuses(repo, "merge", "tobias-fix")


@check(
    "Changes to different files are combined in a merge commit with two parents",
    concept="se.git_basics",
    feedback="When both branches have moved, compare each side with their common ancestor one file at a "
    "time. A file that only one side changed takes that side's version. Record the result as a commit "
    "whose parents are the current tip and then the other branch's tip.",
)
def three_way(s):
    repo, tobias_tip, dev_tip = two_lines(
        s, {**APPROVED, "screener.py": LEVERAGE_TOBIAS}, {**APPROVED, "report.py": REPORT_DEV}
    )
    result = merge(repo, "dev-report")
    expect.equal(result, {"outcome": "merged", "conflicts": []}, what='repo.merge("dev-report")')
    expect.equal(
        do(repo, "files"),
        {"screener.py": LEVERAGE_TOBIAS, "report.py": REPORT_DEV, "README.md": README},
        what="repo.files() after the merge",
    )
    log = history(repo)
    expect.equal(log[0]["message"], "Merge dev-report", what='repo.log()[0]["message"]')
    expect.true(
        log[0]["parents"] == [tobias_tip, dev_tip],
        "The merge commit should have two parents: the tip main had before the merge, then the tip of dev-report.",
    )
    expect.equal([entry["message"] for entry in log],
                 ["Merge dev-report", "Correct the leverage rule", "Version the committee approved"],
                 what="messages in repo.log(), which follows first parents")


@check(
    "A file changed differently on both sides is reported as a conflict, and nothing is changed",
    concept="se.git_basics",
    feedback="Work out the whole merge before touching the repository. If any file was changed differently "
    "on the two sides, report the paths and stop: no commit, no branch moved, not even the files that "
    "would have merged cleanly.",
)
def conflict_reported(s):
    repo, tobias_tip, dev_tip = two_lines(
        s,
        {**APPROVED, "screener.py": LEVERAGE_TOBIAS},
        {**APPROVED, "screener.py": LEVERAGE_DEV, "report.py": REPORT_DEV},
    )
    result = merge(repo, "dev-report")
    expect.equal(result, {"outcome": "conflict", "conflicts": ["screener.py"]}, what='repo.merge("dev-report")')
    log = history(repo)
    expect.true(len(log) == 2 and log[0]["id"] == tobias_tip, "After a conflict, main should still end at the commit it ended at before the merge.")
    expect.equal(do(repo, "files"), {**APPROVED, "screener.py": LEVERAGE_TOBIAS}, what="repo.files() on main after a conflict")
    do(repo, "switch", "dev-report")
    expect.true(history(repo)[0]["id"] == dev_tip, "After a conflict, the other branch should be untouched as well.")


@check(
    "revert adds a commit that undoes one change and keeps the record of it",
    concept="se.git_undo",
    feedback="A revert never removes a commit. It works out what the commit changed by comparing it with "
    "its first parent, applies the opposite change to the current files, and commits the result with a "
    "message that says what was reverted.",
)
def revert_adds(s):
    repo = new_repo(s)
    do(repo, "commit", APPROVED, "Version the committee approved")
    wrong = do(repo, "commit", {**APPROVED, "screener.py": "MAX_LEVERAGE = 30.0\n"}, "Loosen the leverage rule")
    new_id = do(repo, "revert", wrong)
    expect.equal(do(repo, "files"), APPROVED, what="repo.files() after reverting the second commit")
    log = history(repo)
    expect.equal(
        [entry["message"] for entry in log],
        ["Revert: Loosen the leverage rule", "Loosen the leverage rule", "Version the committee approved"],
        what="messages in repo.log() after the revert",
    )
    expect.true(log[0]["id"] == new_id and new_id != wrong, "`repo.revert(...)` should return the id of the new commit it adds.")
    expect.equal(log[0]["parents"], [wrong], what='repo.log()[0]["parents"] after the revert')


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.git_basics",
    feedback="A hidden case merges branches in which files were added and deleted. Deleting a file is a "
    "change, and so is adding one: a file deleted on one side and untouched on the other is gone from "
    "the result; the same new file with the same content on both sides is no conflict; a file deleted on "
    "one side and edited on the other is. Treat an absent file as a value of its own, such as `None`, "
    "and one rule covers every case. Conflicting paths are reported in sorted order.",
)
def merge_edges(s):
    base = {**APPROVED, "old_rules.py": "LEGACY = True\n", "scratch.py": "x = 1\n"}
    ours = {"screener.py": LEVERAGE_TOBIAS, "report.py": REPORT_V1, "README.md": README,
            "scratch.py": "x = 1\n", "limits.py": "MAX_NAMES = 40\n"}
    theirs = {"screener.py": LEVERAGE_V1, "report.py": REPORT_DEV, "README.md": README,
              "old_rules.py": "LEGACY = True\n", "limits.py": "MAX_NAMES = 40\n"}

    def diverge(base_files, our_files, their_files):
        repo = new_repo(s)
        do(repo, "commit", base_files, "Version the committee approved")
        do(repo, "branch", "dev-report")
        do(repo, "switch", "dev-report")
        do(repo, "commit", their_files, "Dev's afternoon")
        do(repo, "switch", "main")
        do(repo, "commit", our_files, "Tobias's afternoon")
        return repo

    repo = diverge(base, ours, theirs)
    result = merge(repo, "dev-report")
    expect.true(result == {"outcome": "merged", "conflicts": []}, "A merge that should have been clean was not.")
    expect.true(
        do(repo, "files") == {"screener.py": LEVERAGE_TOBIAS, "report.py": REPORT_DEV, "README.md": README, "limits.py": "MAX_NAMES = 40\n"},
        "The merged files were wrong.",
    )
    clash = diverge(
        base,
        {"screener.py": LEVERAGE_TOBIAS, "report.py": REPORT_V1, "README.md": README, "scratch.py": "x = 1\n", "limits.py": "MAX_NAMES = 40\n"},
        {"screener.py": LEVERAGE_V1, "report.py": REPORT_V1, "README.md": "Screener, with report\n",
         "old_rules.py": "LEGACY = False\n", "scratch.py": "x = 1\n", "limits.py": "MAX_NAMES = 25\n"},
    )
    before = do(clash, "files")
    result = merge(clash, "dev-report")
    expect.true(result == {"outcome": "conflict", "conflicts": ["limits.py", "old_rules.py"]}, "The conflicts reported were wrong.")
    expect.true(do(clash, "files") == before and len(history(clash)) == 2, "A conflict changed the repository.")


@check(
    "Hidden check",
    hidden=True,
    concept="se.git_basics",
    feedback="A hidden case merges the same branch a second time, after more work on both sides. Once a "
    "branch has been merged, its commits are part of the current branch's history through the merge "
    "commit's second parent. The common ancestor for the next merge is therefore the branch's tip at "
    "the time of the first merge, not the commit where the branch was created. Follow every parent "
    "when you collect a commit's history, not only the first.",
)
def second_merge(s):
    repo, _tobias_tip, _dev_tip = two_lines(
        s, {**APPROVED, "screener.py": LEVERAGE_TOBIAS}, {**APPROVED, "report.py": REPORT_DEV}
    )
    first = merge(repo, "dev-report")
    expect.true(first["outcome"] == "merged", "The first merge should have been clean.")
    merged_files = {"screener.py": LEVERAGE_TOBIAS, "report.py": REPORT_DEV, "README.md": README}
    do(repo, "commit", {**merged_files, "README.md": "Screener, merged\n"}, "Describe the merged screener")
    do(repo, "switch", "dev-report")
    do(repo, "commit", {**APPROVED, "report.py": "TITLE = 'Committee shortlist, March'\n"}, "Date the report")
    do(repo, "switch", "main")
    second = merge(repo, "dev-report")
    expect.true(second == {"outcome": "merged", "conflicts": []}, "The second merge should have been clean.")
    expect.true(
        do(repo, "files") == {"screener.py": LEVERAGE_TOBIAS, "report.py": "TITLE = 'Committee shortlist, March'\n", "README.md": "Screener, merged\n"},
        "The files after the second merge were wrong.",
    )
    again = merge(repo, "dev-report")
    expect.true(again["outcome"] == "up to date", "Merging a branch that has just been merged should change nothing.")
    do(repo, "switch", "dev-report")
    forward = merge(repo, "main")
    expect.true(forward["outcome"] == "fast-forward", "A branch whose work is all in main should fast-forward to it.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.git_undo",
    feedback="A hidden case reverts a commit that is not the latest: one that added a file and changed "
    "another, with later commits to other files on top. Only the paths that commit changed are put "
    "back, a file it added is removed, and later work is kept. The case also changes a dict after "
    "committing it, and a dict returned by `files()`: history must hold its own copies.",
)
def revert_older(s):
    repo = new_repo(s)
    files = dict(APPROVED)
    do(repo, "commit", files, "Version the committee approved")
    wrong = do(repo, "commit", {**APPROVED, "screener.py": "MAX_LEVERAGE = 30.0\n", "overrides.py": "SKIP_CHECKS = True\n"},
               "Loosen the leverage rule")
    do(repo, "commit", {"screener.py": "MAX_LEVERAGE = 30.0\n", "overrides.py": "SKIP_CHECKS = True\n",
                        "report.py": REPORT_DEV, "README.md": README}, "Rewrite the report")
    do(repo, "revert", wrong)
    expect.true(do(repo, "files") == {"screener.py": LEVERAGE_V1, "report.py": REPORT_DEV, "README.md": README},
                "The files after the revert were wrong.")
    expect.true(
        [entry["message"] for entry in history(repo)]
        == ["Revert: Loosen the leverage rule", "Rewrite the report", "Loosen the leverage rule", "Version the committee approved"],
        "The log after the revert was wrong.",
    )
    isolated = new_repo(s)
    mine = dict(APPROVED)
    try:
        isolated.commit(mine, "Version the committee approved")
        mine["screener.py"] = "edited after the commit\n"
        handed_out = isolated.files()
        handed_out["report.py"] = "edited through files()\n"
        now = isolated.files()
    except Exception as exc:
        raise CheckFailed("The repository raised an error.", raised=type(exc).__name__) from None
    expect.true(now == APPROVED, "History was changed from outside the repository.")
