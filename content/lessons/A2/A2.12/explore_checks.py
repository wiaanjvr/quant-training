from qcheck import check, expect


def _seconds(s, name):
    value = s.var(name)
    expect.true(
        isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0,
        f"`{name}` should be the number of seconds the run took.",
    )
    return float(value)


def _total_delay(s):
    delays = s.var("DELAYS")
    expect.true(isinstance(delays, dict) and delays, "`DELAYS` should still be the dict of vendor delays.")
    return sum(delays.values())


@check("the five waits overlapped")
def e1(s):
    concurrent = _seconds(s, "concurrent_seconds")
    sequential = _seconds(s, "sequential_seconds")
    expect.true(
        concurrent < 0.7 * sequential,
        f"`concurrent_seconds` is {concurrent:.2f} against {sequential:.2f} one after another: the waits "
        "did not overlap.",
    )


@check("the slow vendor was abandoned and the others were kept")
def e2(s):
    outcomes = s.var("outcomes")
    expect.true(isinstance(outcomes, list) and outcomes, "`outcomes` should be the list that `gather` returned.")
    timed_out = [item for item in outcomes if isinstance(item, TimeoutError)]
    arrived = [item for item in outcomes if not isinstance(item, BaseException)]
    expect.true(timed_out, "No TimeoutError in `outcomes`: was each fetch wrapped in `asyncio.wait_for`?")
    expect.true(arrived, "Every vendor timed out. Use a timeout that only the slow vendor exceeds.")


@check("a blocking call stalled the loop")
def e3(s):
    blocking = _seconds(s, "blocking_seconds")
    total = _total_delay(s)
    expect.true(
        blocking >= 0.8 * total,
        f"`blocking_seconds` is {blocking:.2f}, well under the {total:.2f} the delays add up to: those "
        "fetches still overlapped. Use `time.sleep` inside `blocking_fetch`.",
    )
