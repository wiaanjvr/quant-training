import os

from qcheck import check, expect


def _seconds(s, name):
    value = s.var(name)
    expect.true(
        isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0,
        f"`{name}` should be the number of seconds the run took.",
    )
    return float(value)


@check("the custodian calls overlapped on a thread pool")
def e1(s):
    threaded = _seconds(s, "io_threaded")
    sequential = _seconds(s, "io_sequential")
    expect.true(
        threaded < 0.5 * sequential,
        f"`io_threaded` is {threaded:.2f} s against {sequential:.2f} s one at a time: the waits did not overlap.",
    )


@check("the simulations ran in separate processes")
def e2(s):
    results = s.var("process_results")
    expect.true(
        isinstance(results, list) and results and all(isinstance(item, dict) and "pid" in item for item in results),
        "`process_results` should be the list of dicts that `simulate` returned.",
    )
    pids = {item["pid"] for item in results}
    expect.true(os.getpid() not in pids, "Those simulations ran in this program's own process, not in worker processes.")
    expect.true(len(pids) >= 2, "Every simulation ran in the same worker process. Use more than one worker.")


@check("the shared ledger lost deposits")
def e3(s):
    raced = s.var("raced_total")
    expect.true(
        isinstance(raced, int) and not isinstance(raced, bool) and 0 < raced < 200,
        "`raced_total` should be the ledger's total after 200 deposits of 1 made from several threads at once.",
    )
