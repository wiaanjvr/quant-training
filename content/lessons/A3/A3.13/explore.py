# Explore: a notebook without Jupyter. Nothing here is graded.
# A notebook is a list of cells and a kernel: one namespace that outlives every cell. Here the kernel is a
# dict, run() executes one cell in it and numbers the execution as Jupyter does, and history keeps the
# record that a saved notebook throws away.
import numpy as np

CELLS = {
    1: "closes = [100.0, 125.0, 80.0, 120.0]",
    2: "closes = closes[1:]            # drop the stale first close",
    3: "growth = closes[-1] / closes[0] * 100\nprint('growth of 100:', round(growth, 2))",
    4: "rng = np.random.default_rng()\ndraws = rng.normal(0.0, 0.01, 3)\nprint('simulated returns:', draws.round(4))",
}

kernel = {"np": np}
counter = {"executions": 0}    # Jupyter's In [n]: it starts again at 1 after a restart
history = []


def run(number):
    """Execute one cell in the kernel, as pressing Shift+Enter does."""
    counter["executions"] += 1
    history.append(number)
    print(f"In [{counter['executions']}]: cell {number}")
    exec(CELLS[number], kernel)


def restart():
    """Kernel > Restart: every variable the cells made is forgotten."""
    kernel.clear()
    kernel["np"] = np
    counter["executions"] = 0
    history.append("restart")
    print("-- kernel restarted --")


def run_all():
    """Every cell, in order, top to bottom."""
    for number in sorted(CELLS):
        run(number)


run(1)
run(2)
run(3)
