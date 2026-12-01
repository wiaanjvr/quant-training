# Git: a history you can trust

The folder holds `screener_final_v3_TOBIAS_fixed.py` and four siblings. Each filename is somebody's attempt
to keep a history by hand, and none of them can answer what Ingrid is asking: which code produced the
approved list, who changed it afterwards, and why. Git can, because of the way it stores a project. Learn
that model and the commands stop being incantations.

## A commit is a snapshot that names its parent

Git identifies everything it stores by a **hash** of its content. A hash function turns any text into a
short id of fixed length. SHA-1 gives 40 hexadecimal characters:

```python
import hashlib

hashlib.sha1("ANNUAL_RATE = 0.0075\n".encode("utf-8")).hexdigest()
# '270a4fcd2a403749b9080a96f0b35b4c66ae314f'
```

The same text gives the same id on every machine. Change one character and the whole id changes.

A **commit** is a small record: the id of a snapshot of every tracked file, the id of the **parent** commit
it was built on, an author, a date and a message. The commit's own id is the hash of that record. Because
the parent's id is part of what is hashed, altering an old commit would change its id, and with it the id
of every commit made since. History cannot be edited quietly, which is the property a regulated firm needs.

`git log` starts at the current commit and follows parents back to the first: who, when and why, newest
first.

## Three copies of your files

| Place | What it holds |
|---|---|
| working tree | the files on disk, as you last saved them |
| staging area (the index) | what the next commit will contain |
| `HEAD` | the last commit on the branch you are on |

```text
git status                    which files differ, and in which of the three places
git add fees.py               copy fees.py from the working tree into the staging area
git diff                      working tree against staging area: changes not yet staged
git diff --staged             staging area against HEAD: what the commit will record
git commit -m "Correct the tier boundary"      record the staging area as a new commit
```

`git commit` records the staging area, not the working tree. That lets you commit one finished change while
another is half done, and it is why a file you forgot to `add` is missing from the commit. A good message
gives the reason for the change: the diff already shows what changed.

## A branch is a name

A **branch** is a movable name for one commit. Creating one copies nothing.

```text
git branch fee-fix            a new name for the current commit
git switch fee-fix            work on it (git switch -c fee-fix does both at once)
git commit ...                the new commit's parent is the old tip, and the name moves to it
git switch main
git merge fee-fix             bring that work into main
```

A merge takes one of two shapes. If `main` has not moved since the branch was made, Git **fast-forwards**:
it slides the name `main` along to the branch's tip and creates no commit. If both have moved, Git finds
their **merge base**, the most recent commit that both histories contain, and compares each side with it:

| Compared with the merge base | Result |
|---|---|
| changed on one side only | that side's version |
| changed in the same way on both | that version |
| changed differently on both | a **conflict**: a person must decide |

A clean three-way merge is recorded as a commit with **two parents**. Real Git makes this comparison line by
line inside each file. The model you will build compares whole files: the same rule at a coarser grain.

## Undoing

| You want to | Command | What it does |
|---|---|---|
| throw away an edit you have not staged | `git restore fees.py` | puts back the staged version of the file |
| take a file out of the next commit | `git restore --staged fees.py` | unstages it and keeps your edit |
| undo a commit that others already have | `git revert <commit>` | adds a **new** commit that applies the opposite change |
| move a branch back | `git reset --hard <commit>` | points the branch at an older commit and makes your files match it; later commits leave its history |

`revert` adds to history and `reset` rewrites it. On a branch that other people share, use `revert`: the
record then shows the mistake and its correction, which is what an auditor wants to see.

## What never belongs in a repository

A repository is copied in full to everyone who works on it, and a commit is permanent. Three kinds of file
must therefore never be committed: secrets such as passwords and API keys (`.env`), client data (the
custodian's exports), and anything that can be rebuilt (`.venv/`, `__pycache__/`). Commit
`requirements.txt`, not the environment it describes.

`.gitignore` lists the patterns Git should pass over, one per line. It is itself committed:

```text
.env
*.csv
.venv/
__pycache__/
```

A pattern ending in `/` matches a directory and so everything beneath it. The others are shell-style
wildcards, which Python can test with `fnmatch`:

```python
from fnmatch import fnmatch

fnmatch("holdings_export.csv", "*.csv")   # True
fnmatch("fees.py", "*.csv")               # False
```

`.gitignore` only keeps *untracked* files from being added. A file that is already committed stays tracked,
and deleting it later leaves every earlier version in the history. A password that was ever committed has
leaked: change the password.

## What a professional would add

A commit id proves exactly which code existed. It does not prove the code was right, and it does not record
what the code was run on. Reproducing the committee's list takes the commit, the pinned packages and the
data as it stood that day, kept somewhere safer than a repository.
