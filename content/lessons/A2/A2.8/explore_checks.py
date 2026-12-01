from qcheck import CheckFailed, check, expect


class _Probe(Exception):
    """An error the checks raise on purpose."""


@check("a block that raised still ran __exit__, which was told why")
def e1(s):
    events = s.var("events")
    expect.true(isinstance(events, list), "`events` should still be the list of recorded events")
    seen = [event for event in events if isinstance(event, str) and event.startswith("exit") and "ValueError" in event]
    expect.true(
        bool(seen),
        "No block has been left through a ValueError yet. Raise one inside a `with Tracked(...)` block and "
        "catch it outside the block.",
    )


@check("locked releases its lock when the block raises")
def e2(s):
    locked = s.fn("locked")
    locks = s.var("locks")
    try:
        with locked("probe.lock"):
            raise _Probe()
    except _Probe:
        pass
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"Using `locked` raised {type(exc).__name__}: {exc}") from None
    else:
        raise CheckFailed(
            "`locked` swallowed an error raised inside its block. Release the lock in `finally` and let the "
            "error carry on."
        )
    expect.true(
        "probe.lock" not in locks,
        "A block inside `locked` raised, and its file is still in `locks`. The line after `yield` never ran.",
    )


@check("a transfer interrupted half-way left both balances as they were")
def e3(s):
    after_crash = s.var("after_crash")
    expect.true(isinstance(after_crash, dict), "`after_crash` should be what `balances()` returned")
    conn = s.var("conn")
    expect.true(
        getattr(conn, "total_changes", 0) > 2,
        "No UPDATE has run on `conn` yet. Execute DEBIT inside a `with conn:` block and raise before CREDIT.",
    )
    expect.equal(after_crash, {"okafor_cash": 250000000, "okafor_settlement": 0}, what="after_crash")
