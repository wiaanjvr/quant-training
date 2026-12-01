from fnmatch import fnmatch
from pathlib import Path


def is_ignored(path, patterns):
    """True if a `.gitignore` holding `patterns` would make Git pass over the file at `path`.

    `path` is relative to the project folder and uses forward slashes. A pattern ending in "/" is tried
    against the directories on the path; any other pattern is tried against every part of it.
    """
    parts = path.split("/")
    directories = parts[:-1]
    for pattern in patterns:
        if pattern.endswith("/"):
            if any(fnmatch(name, pattern[:-1]) for name in directories):
                return True
        elif any(fnmatch(name, pattern) for name in parts):
            return True
    return False


def read_patterns(folder):
    """The patterns in `folder/.gitignore`: its lines, without blanks and comments. Empty if there is no file."""
    ignore_file = Path(folder) / ".gitignore"
    if not ignore_file.exists():
        return []
    lines = [line.strip() for line in ignore_file.read_text(encoding="utf-8").splitlines()]
    return [line for line in lines if line and not line.startswith("#")]


def working_tree(folder):
    """Snapshot of a project folder as Git would see it: relative path -> text, ignored files left out."""
    root = Path(folder)
    patterns = read_patterns(root)
    snapshot = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue                      # Git records files, not folders
        relative = path.relative_to(root).as_posix()
        if is_ignored(relative, patterns):
            continue                      # decided before the file is opened: it may not be text
        snapshot[relative] = path.read_text(encoding="utf-8")
    return snapshot


def status(head, index, working):
    """Compare the last commit, the staging area and the working tree: three sorted lists of paths."""
    staged = sorted(path for path in set(head) | set(index) if head.get(path) != index.get(path))
    unstaged = sorted(path for path in index if working.get(path) != index[path])
    untracked = sorted(path for path in working if path not in index)
    return {"staged": staged, "unstaged": unstaged, "untracked": untracked}


# Scratch area: a small folder to try the functions on.
demo = Path("demo")
(demo / "vh").mkdir(parents=True, exist_ok=True)
(demo / ".venv" / "lib").mkdir(parents=True, exist_ok=True)
(demo / ".gitignore").write_text(".env\n.venv/\n", encoding="utf-8")
(demo / ".env").write_text("VENDOR_PASSWORD=not-for-git\n", encoding="utf-8")
(demo / ".venv" / "lib" / "site.py").write_text("", encoding="utf-8")
(demo / "vh" / "__init__.py").write_text("", encoding="utf-8")
(demo / "vh" / "screener.py").write_text("MIN_MARKET_CAP = 2_000\n", encoding="utf-8")

tree = working_tree(demo)
print(sorted(tree))
print(status({}, {"vh/__init__.py": ""}, tree))
