import re

from qcheck import check, expect


def since_restart(history):
    """The executions after the last restart, or all of them if there was none."""
    if "restart" not in history:
        return list(history)
    return list(history[len(history) - history[::-1].index("restart"):])


def printed(s, prefix):
    return [line for line in s.stdout.splitlines() if line.startswith(prefix)]


@check("cell 2 ran twice before cell 3")
def e1(s):
    expect.true(
        "growth of 100: 150.0" in printed(s, "growth of 100:"),
        "run cell 2 a second time and then cell 3: `run(2)` then `run(3)`",
    )


@check("a cell ran out of order in a fresh kernel")
def e2(s):
    history = s.var("history")
    expect.true(
        s.error is not None and s.error.get("type") == "NameError" and "restart" in history,
        "call `restart()` and then `run(3)` before any other cell",
    )


@check("restart and run all")
def e3(s):
    history = s.var("history")
    expect.true("restart" in history and history.index("restart") > 0, "call `restart()` after some cells have run")
    expect.true(since_restart(history) == [1, 2, 3, 4], "after `restart()`, call `run_all()` and nothing else")
    growth = s.var("kernel").get("growth")
    expect.true(growth is not None and abs(growth - 96.0) < 1e-9, "the clean run's growth of 100 is 96.0")


@check("a seeded cell gives the same draws twice")
def e4(s):
    cells = s.var("CELLS")
    seeded = re.search(r"default_rng\(\s*\d+", str(cells.get(4, "")))
    expect.true(seeded is not None, "give the generator in `CELLS[4]` a seed, such as `default_rng(42)`")
    lines = printed(s, "simulated returns:")
    expect.true(len(lines) >= 2 and lines[-1] == lines[-2], "run cell 4 twice and compare the two lines it prints")
