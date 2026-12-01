class LockFile:
    """Hold a lock file for the length of a `with` block."""

    def __init__(self, path):
        ...


def atomic_write(path):
    """Context manager: yield a file to write to; it replaces `path` only if the block completes."""
    ...


def write_holdings(path, lines):
    """Write `lines` to `path`, one per line, under the lock `path + ".lock"`, replacing the file whole or not at all."""
    ...


# Scratch area: holdings.csv in your workspace is yesterday's good file. Try to damage it.
