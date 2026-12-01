from contextlib import contextmanager


@contextmanager
def audited(trail, action):
    """Context manager: record the start of a block on `trail`, and then how it ended.

    Appends ("start", action), then ("done", action) or ("failed", action, exception type name).
    A failure is recorded and then continues to the caller.
    """
    trail.append(("start", action))
    try:
        yield
    except Exception as error:
        trail.append(("failed", action, type(error).__name__))
        raise
    else:
        trail.append(("done", action))
