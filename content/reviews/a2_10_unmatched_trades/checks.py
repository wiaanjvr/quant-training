import time

from qcheck import CheckFailed, check, expect

ORDER = (
    "A set answers the question quickly and forgets the order the ids arrived in. Use sets to ask whether "
    "an id is booked or already reported, and a list, appended to in the custodian's order, for the answer."
)


def reference_slow(custodian_ids, blotter_ids):
    """Dev's function, exactly as it appears in the starter."""
    missing = []
    for trade_id in custodian_ids:
        if trade_id not in blotter_ids and trade_id not in missing:
            missing.append(trade_id)
    return missing


def quarter_end(count):
    """A deterministic reconciliation: `count` ids a side, about one custodian id in nine not on the blotter."""
    blotter = [f"VH-{(number * 7919) % 100_000:06d}" for number in range(count)]
    custodian = [
        f"VH-{(number * 7919) % 100_000:06d}" if number % 9 else f"CU-{(number * 31) % 200:06d}"
        for number in range(count)
    ]
    return custodian, blotter


def fastest(function, *args, repeat=3):
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        function(*args)
        best = min(best, time.perf_counter() - start)
    return best


@check("unmatched finds the custodian ids that are not on the blotter", concept="py.optimisation")
def finds_missing(s):
    custodian = ["VH-1001", "VH-1002", "CU-7001", "VH-1003", "CU-7002"]
    blotter = ["VH-1003", "VH-1001", "VH-1002", "VH-0999"]
    s.expect_call("unmatched", custodian, blotter, returns=["CU-7001", "CU-7002"])


@check(
    "The ids come back in the order the custodian listed them, not sorted",
    concept="py.optimisation",
    feedback=ORDER + " A faster function that returns a different list is a different function.",
)
def keeps_custodian_order(s):
    custodian = ["ZA-0500", "VH-1001", "CU-7002", "AB-0001", "CU-7001"]
    s.expect_call("unmatched", custodian, ["VH-1001"], returns=["ZA-0500", "CU-7002", "AB-0001", "CU-7001"])


@check(
    "An id the custodian lists several times is reported once, at its first appearance",
    category="edge",
    concept="py.optimisation",
    feedback="The slow version checks `trade_id not in missing` so that a repeated id is reported once. Keep "
    "that behaviour, with a set of the ids already reported in place of the scan.",
)
def repeats_reported_once(s):
    custodian = ["CU-7001", "VH-1001", "CU-7002", "CU-7001", "VH-1001", "CU-7002", "CU-7001"]
    s.expect_call("unmatched", custodian, ["VH-1001", "VH-1001"], returns=["CU-7001", "CU-7002"])


@check("Nothing to report gives an empty list, and the lists passed in are not changed", category="edge", concept="py.optimisation")
def empty_and_unchanged(s):
    s.expect_call("unmatched", [], ["VH-1001"], returns=[])
    s.expect_call("unmatched", ["VH-1001", "VH-1002"], ["VH-1002", "VH-1001"], returns=[])
    s.expect_call("unmatched", ["CU-7001"], [], returns=["CU-7001"])
    result = s.expect_no_mutation("unmatched", ["VH-1002", "CU-7001", "VH-1001"], ["VH-1001", "VH-1002"])
    expect.is_type(result, list, what="unmatched(custodian_ids, blotter_ids)")


@check(
    "At least 10 times faster than unmatched_slow on 4,000 ids a side, with the same list",
    category="efficiency",
    concept="py.complexity",
    feedback="`x not in a_list` reads down the list, and the slow version does that twice for every "
    "custodian id, so the work grows with the square of the file. Build a set from the blotter once, "
    "before the loop: membership of a set does not depend on its size.",
)
def ten_times_faster(s):
    custodian, blotter = quarter_end(4_000)
    slow = float("inf")
    for _ in range(2):
        start = time.perf_counter()
        expected = reference_slow(custodian, blotter)
        slow = min(slow, time.perf_counter() - start)
    actual = s.call("unmatched", custodian, blotter)
    if actual != expected:
        if isinstance(actual, list) and sorted(actual) == sorted(expected):
            detail = "It has the right ids in a different order."
        elif isinstance(actual, (list, set, tuple)):
            detail = f"It has {len(actual)} ids where the slow version has {len(expected)}."
        else:
            detail = f"It is a {type(actual).__name__}, not a list."
        raise CheckFailed(
            "No timing was taken, because on 4,000 ids a side `unmatched` does not return the same list as "
            f"`unmatched_slow`. {detail}"
        )
    function = s.fn("unmatched")
    fast = fastest(function, custodian, blotter, repeat=1)
    if slow / max(fast, 1e-9) >= 2.5:
        fast = min(fast, fastest(function, custodian, blotter, repeat=4))
    ratio = slow / max(fast, 1e-9)
    expect.true(
        ratio >= 10,
        f"On 4,000 ids a side `unmatched` took {fast * 1000:.1f} ms against {slow * 1000:.1f} ms for "
        f"`unmatched_slow`, which makes it {ratio:.1f} times as fast. Dev asked for at least 10 times.",
    )
