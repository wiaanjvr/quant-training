import threading
from concurrent.futures import ThreadPoolExecutor


def load_positions(client_ids, fetch, max_workers=8):
    """Fetch every client's positions on a thread pool.

    Returns (loaded, failed): client id -> positions for the clients that loaded, and
    client id -> error text for those the custodian dropped. Both keep the order of client_ids.
    """
    client_ids = list(client_ids)
    loaded = {}
    failed = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        # Submitting only schedules the calls. All of them are waiting before the first result is read.
        futures = [pool.submit(fetch, client_id) for client_id in client_ids]
        for client_id, future in zip(client_ids, futures):
            try:
                loaded[client_id] = future.result()
            except ConnectionError as error:
                failed[client_id] = str(error)
    return loaded, failed


class ControlTotal:
    """A running total kept in a slow shared sheet, safe to add to from many threads at once."""

    def __init__(self, sheet):
        self._sheet = sheet
        self._lock = threading.Lock()   # one lock for this total, shared by every thread that uses it

    def add(self, amount):
        """Add amount to the total in the sheet. The read and the write happen as one step."""
        with self._lock:
            self._sheet.write(self._sheet.read() + amount)
