from qcheck import check, expect

NAMES = {
    "stg_clients", "stg_accounts", "stg_securities", "stg_holdings", "stg_fx_latest",
    "dim_client", "dim_security", "fct_positions", "exposure_report",
}


def _message(s):
    return (s.error or {}).get("message", "") or ""


@check("alphabetical order broke the build")
def e1(s):
    expect.true("sorted(models)" in s.source.replace(" ", ""), "set `dev_order = sorted(models)`")
    expect.true("no such table" in _message(s) and "not_built_yet" not in _message(s), "run it and read the error")


@check("the order came from the graph")
def e2(s):
    order = s.var("order")
    expect.true(isinstance(order, list) and set(order) == NAMES, "`order` should be a list of the nine model names")
    deps = s.var("deps")
    position = {name: i for i, name in enumerate(order)}
    expect.true(all(position[d] < position[m] for m in order for d in deps.get(m, ())), "every model should come after the models it reads")


@check("a view was built before its input")
def e3(s):
    expect.true("not_built_yet" in _message(s), "create the view `early_report`, then query it")


@check("the grain of fct_positions was tested")
def e4(s):
    failing = s.var("failing")
    expect.true(isinstance(failing, list), "`failing` should be the list of rows the test query returns")
    expect.true("having" in s.source.lower(), "the test needs GROUP BY ... HAVING COUNT(*) > 1")
