import copy
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

FEES_V1 = "ANNUAL_RATE = 0.0075\n"
FEES_V2 = "ANNUAL_RATE = 0.0085\n"
SCREENER_V1 = "MIN_MARKET_CAP = 2_000\n"
SCREENER_V2 = "MIN_MARKET_CAP = 2_000\nMAX_LEVERAGE = 3.0\n"

DEV_IGNORE = "# never commit these\n.env\n*.csv\n\n.venv/\n__pycache__/\n"
DEV_KEPT = {
    ".gitignore": DEV_IGNORE,
    "README.md": "Screener\n",
    "requirements.txt": "numpy==2.2.6\npandas==2.3.3\n",
    "vh/__init__.py": "",
    "vh/fees.py": FEES_V1,
    "vh/screener.py": SCREENER_V2,
}
DEV_IGNORED = {
    ".env": "VENDOR_PASSWORD=not-for-git\n",
    "exports/holdings_2026-03.csv": "client,ticker,quantity\nOkafor Family Trust,HLX,12000\n",
    ".venv/pyvenv.cfg": "home = /usr/local/bin\n",
    ".venv/lib/python3.12/site-packages/numpy/__init__.py": "# numpy\n",
    "vh/__pycache__/screener.cpython-312.pyc": "cache\n",
}

PARTS = (
    "Split the path on `/` into its parts. A pattern ending in `/` is tried, without the slash, against the "
    "directory parts only (every part but the last). Any other pattern is tried against every part. One "
    "matching pattern is enough, and every pattern must be tried before the answer is no."
)


def build(folder, files, binary=None):
    """Create a project folder in the workspace."""
    root = Path(folder)
    for relative, text in files.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    for relative, data in (binary or {}).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return str(folder)


def read_tree(s, folder, expected):
    """Call working_tree and explain any difference from the expected snapshot in terms of paths."""
    label = f"working_tree({folder!r})"
    result = s.call("working_tree", folder)
    expect.is_type(result, dict, what=label)
    prefixed = [path for path in result if str(path).startswith((folder + "/", "/", "./"))]
    expect.true(
        not prefixed,
        f"`{label}` has the key {short(prefixed[0]) if prefixed else ''}. Paths should be relative to the "
        "folder, with forward slashes: `path.relative_to(folder).as_posix()`.",
    )
    extra = sorted(set(result) - set(expected))
    missing = sorted(set(expected) - set(result))
    expect.true(not extra, f"`{label}` includes {extra}, which should not be in the snapshot.")
    expect.true(not missing, f"`{label}` is missing {missing}.")
    for path, text in expected.items():
        expect.equal(result[path], text, what=f"{label}[{path!r}]")
    return result


def ignored(s, path, patterns, wanted):
    label = f"is_ignored({path!r}, {patterns!r})"
    actual = s.call("is_ignored", path, patterns)
    expect.true(actual is wanted, f"`{label}` should give {wanted}, but it gave {short(actual)}.")


def run_status(s, head, index, working, label):
    result = s.call("status", head, index, working)
    expect.is_type(result, dict, what=label)
    missing = [key for key in ("staged", "unstaged", "untracked") if key not in result]
    expect.true(not missing, f'`{label}` should have the keys "staged", "unstaged" and "untracked", but {missing} is missing.')
    return result


@check("`*.csv` and `.env` ignore the export and the password file, wherever they sit", concept="se.gitignore", feedback=PARTS)
def wildcards(s):
    ignored(s, "exports/holdings_2026-03.csv", ["*.csv"], True)
    ignored(s, "exports/holdings_2026-03.csv", [".env", "*.csv"], True)
    ignored(s, ".env", [".env", "*.csv"], True)
    ignored(s, "config/.env", [".env"], True)
    ignored(s, "vh/screener.py", [".env", "*.csv"], False)


@check("`.venv/` and `__pycache__/` ignore everything beneath those directories", concept="py.venv", feedback=PARTS)
def directories(s):
    ignored(s, ".venv/pyvenv.cfg", [".venv/"], True)
    ignored(s, ".venv/lib/python3.12/site-packages/numpy/__init__.py", [".venv/", "__pycache__/"], True)
    ignored(s, "vh/__pycache__/screener.cpython-312.pyc", [".venv/", "__pycache__/"], True)
    ignored(s, "vh/screener.py", [".venv/", "__pycache__/"], False)
    ignored(s, "requirements.txt", [".venv/", "__pycache__/"], False)


@check("Names that only resemble a pattern are kept", category="edge", concept="se.gitignore", feedback=PARTS)
def near_misses(s):
    ignored(s, "env.py", [".env"], False)
    ignored(s, "vh/csv_tools.py", ["*.csv"], False)
    ignored(s, "vh/venv_check.py", [".venv/"], False)
    ignored(s, "build", ["build/"], False)
    ignored(s, "docs/build", ["build/"], False)
    ignored(s, "build/report.txt", ["build/"], True)
    ignored(s, "exports/holdings.csv", [], False)


@check(
    "working_tree returns Dev's code and leaves out what must never be committed",
    concept="se.gitignore",
    feedback="Read the patterns from the folder's `.gitignore`, walk the folder, and keep each file whose "
    "relative path `is_ignored` does not match. The environment, the caches, the client export and the "
    "password file stay out; `requirements.txt` and `.gitignore` itself go in.",
)
def tree_contents(s):
    folder = build("screener_draft", {**DEV_KEPT, **DEV_IGNORED})
    read_tree(s, folder, DEV_KEPT)


@check(
    "With no `.gitignore` nothing is ignored; an empty file is kept and an empty folder is not an entry",
    category="edge",
    concept="py.packages",
    feedback="A missing `.gitignore` means an empty list of patterns, not an error. Git records files, so "
    "a folder is never an entry, and a file with no content is still a file: `vh/__init__.py` is what "
    "makes `vh` a package.",
)
def tree_edges(s):
    files = {"vh/__init__.py": "", "vh/returns.py": "def simple_return(start, end):\n    return end / start - 1\n", "notes/todo.txt": "ask Tobias\n"}
    folder = build("returns_draft", files)
    (Path(folder) / "docs").mkdir(exist_ok=True)
    read_tree(s, folder, files)


@check(
    "Ignored files are never opened",
    category="edge",
    concept="py.files",
    feedback="A compiled cache is not text, and `read_text` fails on it. Decide whether a path is ignored "
    "before you open the file, not after.",
)
def tree_binary(s):
    files = {".gitignore": "__pycache__/\n*.pyc\n", "vh/__init__.py": "", "vh/fees.py": FEES_V1}
    binary = {"vh/__pycache__/fees.cpython-312.pyc": b"\xcb\r\r\n\x00\x00\x00\x00\xff\xfe\x80\x81", "old_fees.pyc": b"\xff\xfe\x00\x80"}
    folder = build("fees_draft", files, binary)
    read_tree(s, folder, files)


@check("status sorts the paths into staged, unstaged and untracked", concept="se.git_basics",
       feedback="`staged` compares the last commit with the staging area. `unstaged` compares the staging area with "
       "the working tree. `untracked` is what the working tree has and the staging area does not.")
def status_example(s):
    head = {"README.md": "Screener\n", "vh/__init__.py": "", "vh/fees.py": FEES_V1, "vh/screener.py": SCREENER_V1}
    index = {"vh/__init__.py": "", "vh/fees.py": FEES_V2, "vh/screener.py": SCREENER_V1, "vh/report.py": "TITLE = 'Shortlist'\n"}
    working = {
        "vh/__init__.py": "", "vh/fees.py": FEES_V2, "vh/screener.py": SCREENER_V2,
        "vh/report.py": "TITLE = 'Committee shortlist'\n", "notes.txt": "ask Tobias\n",
    }
    result = run_status(s, head, index, working, "status(head, index, working)")
    expect.equal(result["staged"], ["README.md", "vh/fees.py", "vh/report.py"], what='status(head, index, working)["staged"]')
    expect.equal(result["unstaged"], ["vh/report.py", "vh/screener.py"], what='status(head, index, working)["unstaged"]')
    expect.equal(result["untracked"], ["notes.txt"], what='status(head, index, working)["untracked"]')


@check("status: a clean tree, a first commit, and a file deleted on disk", category="edge", concept="se.git_undo",
       feedback="Use `.get(path)` so that a file missing from one snapshot compares as `None`. One comparison then "
       "covers files that were added, changed and deleted.")
def status_edges(s):
    project = {"vh/__init__.py": "", "vh/fees.py": FEES_V1}
    clean = run_status(s, project, dict(project), dict(project), "status(project, project, project)")
    expect.equal(clean, {"staged": [], "unstaged": [], "untracked": []}, what="status(project, project, project)")
    first = run_status(s, {}, dict(project), dict(project), "status({}, project, project)")
    expect.equal(first["staged"], ["vh/__init__.py", "vh/fees.py"], what='status({}, project, project)["staged"]')
    nothing_added = run_status(s, {}, {}, dict(project), "status({}, {}, project)")
    expect.equal(nothing_added, {"staged": [], "unstaged": [], "untracked": ["vh/__init__.py", "vh/fees.py"]}, what="status({}, {}, project)")
    deleted = run_status(s, project, dict(project), {"vh/__init__.py": ""}, "status(project, project, working)")
    expect.equal(deleted["unstaged"], ["vh/fees.py"], what='status(project, project, working)["unstaged"] after vh/fees.py was deleted on disk')
    expect.equal(deleted["staged"], [], what='status(project, project, working)["staged"] after vh/fees.py was deleted on disk')


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.gitignore",
    feedback="A hidden case uses a wildcard inside a directory pattern, a plain name that matches a "
    "directory part-way down a path, and a project folder that itself sits inside another folder, with an "
    "ignored directory two levels down. Work on the parts of the path relative to the project folder: a "
    "pattern ending in `/` is tried against the directory parts, any other pattern against every part.",
)
def hidden_ignore(s):
    cases = [
        ("vh_analytics.egg-info/PKG-INFO", ["*.egg-info/"], True),
        ("docs/build/html/index.html", ["build/"], True),
        ("exports/2026/q1/holdings.txt", ["exports"], True),
        ("config/secrets.toml", ["*.csv", "secrets.*"], True),
        ("vh/exports.py", ["exports"], False),
        ("reports/q1/q2/summary.py", [".venv/", "*.csv", "__pycache__/"], False),
        ("vh/egg-info", ["*-info/"], False),
    ]
    for path, patterns, wanted in cases:
        actual = s.call("is_ignored", path, patterns)
        expect.true(actual is wanted, "A path was classified wrongly.")
    kept = {".gitignore": ".venv/\nlocal_*\n", "tools/check.py": "print('ok')\n", "vh/__init__.py": ""}
    dropped = {
        "tools/.venv/lib/vh/fees.py": FEES_V1,
        "tools/.venv/pyvenv.cfg": "home = /usr/local/bin\n",
        "local_settings.py": "DEBUG = True\n",
        "vh/local_overrides/fees.py": FEES_V2,
    }
    folder = build("clients/marchetti/draft", {**kept, **dropped})
    result = s.call("working_tree", folder)
    expect.true(result == kept, "The snapshot of a nested project folder was wrong.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.git_basics",
    feedback="A hidden case stages an empty file for the first time, empties a file that had content, and "
    "passes its paths in no particular order. An absent file and an empty file are different things: "
    "compare what `.get(path)` returns, where absent is `None`, and do not rely on a value being truthy. "
    "Each of the three lists is sorted, and the dicts you were given are left as they were.",
)
def hidden_status(s):
    head = {"vh/screener.py": SCREENER_V1, "README.md": "Screener\n"}
    index = {"vh/screener.py": SCREENER_V1, "vh/__init__.py": "", "README.md": ""}
    working = {"zz_notes.txt": "", "vh/screener.py": "", "vh/__init__.py": "", "README.md": "", "a_scratch.py": "x = 1\n"}
    before = copy.deepcopy((head, index, working))
    result = s.expect_no_mutation("status", head, index, working)
    expect.true((head, index, working) == before, "The snapshots were changed.")
    expect.true(isinstance(result, dict), "status should return a dict.")
    expect.true(result.get("staged") == ["README.md", "vh/__init__.py"], "The staged list was wrong.")
    expect.true(result.get("unstaged") == ["vh/screener.py"], "The unstaged list was wrong.")
    expect.true(result.get("untracked") == ["a_scratch.py", "zz_notes.txt"], "The untracked list was wrong.")
