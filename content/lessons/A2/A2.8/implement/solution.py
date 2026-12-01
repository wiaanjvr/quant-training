from contextlib import contextmanager, suppress
from pathlib import Path


class LockFile:
    """Hold a lock file for the length of a `with` block.

    Entering creates the file, or raises FileExistsError if another job already holds it.
    Leaving removes it, whether the block finished or raised.
    """

    def __init__(self, path):
        self.path = Path(path)

    def __enter__(self):
        with open(self.path, "x"):    # "x" creates the file and fails if it is already there
            pass
        return self

    def __exit__(self, exc_type, exc, tb):
        self.path.unlink()
        return False                  # never hide the error that ended the block


@contextmanager
def atomic_write(path):
    """Context manager: yield a file to write to; it replaces `path` only if the block completes."""
    temporary = Path(f"{path}.tmp")
    completed = False
    try:
        with open(temporary, "w") as handle:
            yield handle
        completed = True
    finally:
        if completed:
            temporary.replace(path)   # one step: readers see the old file or the new one
        else:
            with suppress(FileNotFoundError):
                temporary.unlink()


def write_holdings(path, lines):
    """Write `lines` to `path`, one per line, under the lock `path + ".lock"`, replacing the file whole or not at all."""
    with LockFile(f"{path}.lock"), atomic_write(path) as handle:
        for line in lines:
            handle.write(line + "\n")
