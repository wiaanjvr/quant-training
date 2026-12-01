import threading
import time

from qcheck import check, expect

CLIENTS = ["Okafor", "Marchetti", "Lindqvist", "Adeyemi", "Castell", "Brandt", "Novak", "Iyer"]


class DocumentService:
    """A simulated document service that records how it was used."""

    def __init__(self, delay=0.02, missing=(), delays=None):
        self.delay = delay
        self.delays = delays or {}
        self.missing = set(missing)
        self.calls = []
        self.active = 0
        self.peak = 0
        self._lock = threading.Lock()

    def __call__(self, client_id):
        with self._lock:
            self.calls.append(client_id)
            self.active += 1
            self.peak = max(self.peak, self.active)
        try:
            time.sleep(self.delays.get(client_id, self.delay))
            if client_id in self.missing:
                raise RuntimeError(f"no template for {client_id}")
            return f"Statement for {client_id}"
        finally:
            with self._lock:
                self.active -= 1

    def __deepcopy__(self, memo):
        return self

    def __repr__(self):
        return "render"


@check("Every client's statement is returned, in the order asked for", concept="py.thread_pools",
       feedback="Pair each statement with the client it was requested for, not with the order in which "
       "the requests happen to finish.")
def in_order(s):
    delays = {client: 0.04 - 0.004 * index for index, client in enumerate(CLIENTS)}
    render = DocumentService(delays=delays)
    result = s.call("render_statements", CLIENTS, render)
    expect.is_type(result, dict, what="render_statements(client_ids, render)")
    expect.equal(list(result), CLIENTS, what="list(render_statements(client_ids, render))")
    expect.equal(result, {client: f"Statement for {client}" for client in CLIENTS}, what="render_statements(client_ids, render)")
    expect.equal(sorted(render.calls), sorted(CLIENTS), what="the clients render was called with")


@check("The waits overlap: eight 0.05-second requests take far less than 0.40 seconds", category="efficiency",
       concept="py.thread_pools",
       feedback="Submit every request to a thread pool before you ask for the first result. A loop that "
       "renders one statement and collects it before starting the next is still a queue.")
def waits_overlap(s):
    render = DocumentService(delay=0.05)
    started = time.perf_counter()
    s.call("render_statements", CLIENTS, render, max_workers=8)
    elapsed = time.perf_counter() - started
    expect.true(
        render.peak >= 2 and elapsed < 0.3,
        f"Eight requests of 0.05 seconds took {elapsed:.2f} seconds, with at most {render.peak} in flight "
        "at once. One at a time takes 0.40 seconds; all eight together take about 0.05.",
    )


@check("Never more than max_workers requests are in flight", category="edge", concept="py.thread_pools",
       feedback="`max_workers` is the document service's limit. Make it the size of the pool; do not "
       "start one thread per client.")
def stays_within_limit(s):
    render = DocumentService(delay=0.02)
    s.call("render_statements", CLIENTS, render)
    expect.true(
        2 <= render.peak <= 4,
        f"With the default `max_workers=4` and eight clients, the number of requests in flight peaked at "
        f"{render.peak}. It should reach 4 and never pass it.",
    )
    render = DocumentService(delay=0.005)
    s.call("render_statements", CLIENTS[:4], render, max_workers=1)
    expect.equal(render.peak, 1, what="the peak number of requests in flight with max_workers=1")


@check("A missing template gives None for that client and does not lose the others", category="edge",
       concept="py.thread_pools",
       feedback="`future.result()` re-raises the error from that one request. Catch `RuntimeError` "
       "around each result separately and store `None` for that client.")
def missing_template(s):
    render = DocumentService(missing={"Lindqvist", "Novak"})
    result = s.call("render_statements", CLIENTS, render)
    expected = {client: f"Statement for {client}" for client in CLIENTS}
    expected["Lindqvist"] = None
    expected["Novak"] = None
    expect.equal(result, expected, what="render_statements(client_ids, render)")
    expect.equal(list(result), CLIENTS, what="list(render_statements(client_ids, render))")


@check("No clients, no statements", category="edge", concept="py.thread_pools")
def nobody(s):
    expect.equal(s.call("render_statements", [], DocumentService()), {}, what="render_statements([], render)")
