import multiprocessing
from concurrent.futures import ProcessPoolExecutor

from risklib import simulate_tail


def stress_client(task):
    """Every scenario for one portfolio: the unit of work handed to a worker process.

    `task` is a pair (portfolio, scenarios). Defined at the top level so that a worker can find it by
    name, and pure: it reads its arguments and returns a list of TailResult, nothing else.
    """
    portfolio, scenarios = task
    return [simulate_tail(portfolio, scenario) for scenario in scenarios]


def run_stress(portfolios, scenarios, workers=4):
    """Stress every portfolio under every scenario.

    Returns client id -> list of TailResult (one per scenario, in the order of `scenarios`), with the
    clients in the order of `portfolios`. Each portfolio is sent to a worker once, with all its scenarios.
    """
    portfolios = list(portfolios)
    scenarios = list(scenarios)
    tasks = [(portfolio, scenarios) for portfolio in portfolios]
    if workers <= 1 or len(tasks) <= 1:
        # A pool costs more to start than it can save here.
        results = [stress_client(task) for task in tasks]
    else:
        fork = multiprocessing.get_context("fork")
        with ProcessPoolExecutor(max_workers=min(workers, len(tasks)), mp_context=fork) as pool:
            results = list(pool.map(stress_client, tasks))   # in the order of tasks; re-raises a worker's error
    return {portfolio.client_id: result for portfolio, result in zip(portfolios, results)}


def worst_by_client(report):
    """Return client id -> (scenario name, tail_return) for each client's most damaging scenario.

    tail_return is a decimal return; the most negative one is the worst.
    """
    worst = {}
    for client_id, results in report.items():
        hardest = min(results, key=lambda result: result.tail_return)
        worst[client_id] = (hardest.scenario, hardest.tail_return)
    return worst
