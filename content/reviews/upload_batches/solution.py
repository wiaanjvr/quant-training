from itertools import islice


def batches(items, size):
    """Yield lists of up to `size` consecutive items from any iterable, each as soon as it is full."""
    stream = iter(items)
    while True:
        batch = list(islice(stream, size))
        if not batch:
            return
        yield batch
