"""The sandbox really runs Python, and really refuses what it should."""

from __future__ import annotations

from pathlib import Path

from app.engine.executor import Job, Limits

CHECKS = '''
from qcheck import check, expect

@check("doubles", concept="py.functions_intro")
def doubles(s):
    s.expect_call("double", 4, returns=8)

@check("Hidden check", hidden=True, category="edge", feedback="Think about negative numbers.")
def negatives(s):
    s.expect_call("double", -3, returns=-6)
'''


def test_runs_real_python_and_inspects_variables(executor):
    result = executor.run(Job(code="total = 0.1 + 0.2\nnames = ['HLX', 'ORB']\nprint(total)\n"))
    assert result.status == "ok"
    assert result.stdout.strip() == "0.30000000000000004"
    variables = {v["name"]: v for v in result.variables}
    assert variables["total"]["type"] == "float"
    assert variables["names"]["length"] == 2


def test_runtime_error_has_user_only_traceback(executor):
    result = executor.run(Job(code="def f(x):\n    return 1 / x\n\nf(0)\n"))
    assert result.status == "error"
    assert result.error["type"] == "ZeroDivisionError"
    assert result.error["line"] == 2 and result.error["function"] == "f"
    assert "runner.py" not in result.error["traceback"]


def test_syntax_error_is_reported_with_position(executor):
    result = executor.run(Job(code="if True\n    pass\n"))
    assert result.error["type"] == "SyntaxError" and result.error["line"] == 1


def test_dataframes_and_figures_are_captured(executor):
    code = (
        "import pandas as pd\nimport matplotlib.pyplot as plt\n"
        "frame = pd.DataFrame({'price': [10.0, 11.0, 12.5]})\nframe.plot()\n"
    )
    result = executor.run(Job(code=code))
    assert result.status == "ok", result.error
    frame = next(v for v in result.variables if v["name"] == "frame")
    assert frame["kind"] == "dataframe" and frame["preview"]["rows"][2] == [12.5]
    assert len(result.figures) == 1 and len(result.figures[0]) > 1000


def test_milestone_5_ml_libraries_are_available(executor):
    code = (
        "import sklearn\n"
        "import statsmodels\n"
        "import xgboost\n"
        "import lightgbm\n"
        "import catboost\n"
        "import torch\n"
        "print(sklearn.__version__, statsmodels.__version__, torch.__version__)\n"
    )
    result = executor.run(Job(code=code))
    assert result.status == "ok", result.error


def test_m5_docker_executor_manifest_exists():
    from app.engine.executor import DockerExecutor

    dockerfile = Path(__file__).resolve().parent.parent / "sandbox" / "Dockerfile"
    assert dockerfile.exists()
    assert DockerExecutor.__name__ == "DockerExecutor"


def test_network_is_blocked(executor):
    result = executor.run(Job(code="import socket\nsocket.create_connection(('1.1.1.1', 80), timeout=2)\n"))
    assert result.status == "error" and result.error["type"] == "PermissionError"


def test_writes_outside_the_workspace_are_blocked(executor, tmp_path):
    target = Path.home() / "quantum-sandbox-escape-test.txt"
    result = executor.run(Job(code=f"open({str(target)!r}, 'w').write('x')\n"))
    assert result.status == "error" and result.error["type"] == "PermissionError"
    assert not target.exists()


def test_writes_inside_the_workspace_are_allowed(executor):
    result = executor.run(Job(code="open('notes.txt', 'w').write('fine')\nprint(open('notes.txt').read())\n"))
    assert result.status == "ok" and result.stdout.strip() == "fine"


def test_market_environment_replaces_standard_price_index_and_regime_files(executor):
    root = Path("../content/datasets/v1")
    result = executor.run(Job(
        code=(
            "import pandas as pd\n"
            "prices = pd.read_csv('prices.csv')\n"
            "index = pd.read_csv('index.csv')\n"
            "regimes = pd.read_csv('regimes.csv')\n"
            "print(len(prices), list(prices.columns), prices.close.iloc[-1], "
            "index.level.iloc[-1], regimes.regime.iloc[-1])"
        ),
        files={
            "prices.csv": root / "market/prices.csv",
            "index.csv": root / "market/index.csv",
            "regimes.csv": root / "market/regimes.csv",
            ".market_environment/bear_prices.parquet": root / "environments/bear_prices.parquet",
            ".market_environment/bear_market.csv": root / "environments/bear_market.csv",
        },
        market_environment="bear",
    ))
    assert result.status == "ok", result.error
    assert result.stdout.startswith("46980 ['date', 'ticker', 'close', 'volume']")
    assert "99.37" in result.stdout and "334.59" in result.stdout
    assert "calm" in result.stdout and "159.37" not in result.stdout and "1139.57" not in result.stdout


def test_market_environment_preserves_parquet_date_schema_for_joins(executor):
    root = Path("../content/datasets/v1")
    result = executor.run(Job(
        code=(
            "import polars as pl\n"
            "prices = pl.scan_parquet('prices.parquet')\n"
            "fees = pl.DataFrame({'fee_date': ['2023-11-01'], 'ticker': ['ABE']})"
            ".with_columns(pl.col('fee_date').str.to_date())\n"
            "joined = fees.lazy().join(prices, left_on=['fee_date', 'ticker'], "
            "right_on=['date', 'ticker']).collect()\n"
            "print(joined.height, joined.schema['fee_date'], joined['close'][0])"
        ),
        files={
            "prices.parquet": root / "market/prices.parquet",
            ".market_environment/bear_prices.parquet": root / "environments/bear_prices.parquet",
            ".market_environment/bear_market.csv": root / "environments/bear_market.csv",
        },
        market_environment="bear",
    ))
    assert result.status == "ok", result.error
    assert result.stdout.strip() == "1 Date 90.98"


def test_subprocesses_are_blocked(executor):
    result = executor.run(Job(code="import os\nos.system('echo escaped')\n"))
    assert result.status == "error" and result.error["type"] == "PermissionError"
    assert "escaped" not in result.stdout


def test_a_run_can_be_cancelled_from_an_external_event(executor):
    import threading

    cancel_event = threading.Event()

    def cancel():
        cancel_event.set()

    timer = threading.Timer(0.05, cancel)
    timer.start()
    result = executor.run(Job(code="while True:\n    pass\n", cancel_event=cancel_event))
    timer.join()
    assert result.status == "cancelled"
    assert result.error["type"] == "JobCancelled"


def test_infinite_loop_is_stopped_with_location(executor):
    result = executor.run(Job(code="count = 0\nwhile True:\n    count += 1\n", limits=Limits(run_s=1.0, wall_s=5)))
    assert result.error["type"] == "TimeLimitExceeded" and result.error["line"] in (2, 3)
    assert any(v["name"] == "count" for v in result.variables)  # state at the moment it was stopped


def test_memory_hog_is_killed(executor):
    code = "blocks = []\nwhile True:\n    blocks.append(bytearray(16 * 1024 * 1024))\n"
    result = executor.run(Job(code=code, limits=Limits(memory_mb=200, wall_s=8)))
    assert result.status == "memory"


def test_output_flood_is_truncated(executor):
    result = executor.run(Job(code="for i in range(200000):\n    print('x' * 50)\n", limits=Limits(output_chars=5000)))
    assert len(result.stdout) <= 5000 and result.stdout_truncated


def test_checks_report_visible_detail_and_hide_hidden_inputs(executor):
    result = executor.run(Job(code="def double(x):\n    return abs(x) * 2\n", checks=CHECKS))
    by_id = {c["id"]: c for c in result.checks}
    assert by_id["doubles"]["passed"]
    hidden = by_id["negatives"]
    assert not hidden["passed"] and hidden["message"] == "Think about negative numbers."
    assert "-3" not in hidden["message"] and "-6" not in hidden["message"]


def test_missing_return_gets_a_teaching_message(executor):
    result = executor.run(Job(code="def double(x):\n    x * 2\n", checks=CHECKS))
    assert "no `return` statement" in result.checks[0]["message"]


def test_check_timeout_does_not_take_down_the_run(executor):
    code = "def double(x):\n    while True:\n        pass\n"
    result = executor.run(Job(code=code, checks=CHECKS, limits=Limits(check_s=0.3)))
    assert [c["kind"] for c in result.checks] == ["timeout", "timeout"]


def test_job_file_with_hidden_checks_is_not_readable_by_player_code(executor):
    result = executor.run(Job(code="import os\nprint(sorted(os.listdir('.')))\n", checks=CHECKS))
    assert ".job.json" not in result.stdout


# ---------------------------------------------------------------------------- Milestone 2 features

SQL_CHECKS = '''
from qcheck import check, expect

REFERENCE = "SELECT sector, COUNT(*) AS companies FROM securities GROUP BY sector ORDER BY companies DESC, sector"

@check("One row per sector, largest first", concept="sql.group_by")
def per_sector(s):
    s.expect_result(REFERENCE, ordered=True)

@check("Verified by hand")
def literal(s):
    s.expect_result(rows=[("Healthcare", 2), ("Energy", 1)], columns=["sector", "companies"], ordered=True)

@check("Hidden check", hidden=True, category="edge", feedback="Think about what GROUP BY does to duplicates.")
def uses_group_by(s):
    expect.true(s.sql_uses("group by"), "no GROUP BY")
'''


def _database(tmp_path):
    import sqlite3

    path = tmp_path / "firm.db"
    connection = sqlite3.connect(path)
    connection.executescript(
        "CREATE TABLE securities(ticker TEXT PRIMARY KEY, sector TEXT);"
        "INSERT INTO securities VALUES ('HLX','Healthcare'),('FNM','Healthcare'),('SLP','Energy');"
    )
    connection.commit()
    connection.close()
    return path


def test_sql_is_run_and_compared_as_a_result_set(executor, tmp_path):
    database = _database(tmp_path)
    good = "-- companies per sector\nSELECT sector, COUNT(*) AS companies\nFROM securities\nGROUP BY sector\nORDER BY companies DESC, sector;"
    result = executor.run(Job(code=good, checks=SQL_CHECKS, files={"firm.db": database}, language="sql", database="firm.db"))
    assert result.status == "ok" and all(c["passed"] for c in result.checks), result.checks
    grid = result.variables[0]
    assert grid["name"] == "result" and grid["preview"]["columns"] == ["sector", "companies"]
    assert grid["preview"]["rows"][0] == ["Healthcare", 2]

    wrong = "SELECT sector, COUNT(*) AS n FROM securities GROUP BY sector ORDER BY sector"
    result = executor.run(Job(code=wrong, checks=SQL_CHECKS, files={"firm.db": database}, language="sql", database="firm.db"))
    assert "specification asks for (sector, companies)" in result.checks[0]["message"]


def test_sql_errors_time_limits_and_isolation(executor, tmp_path):
    import sqlite3

    database = _database(tmp_path)
    job = lambda code, **kw: Job(code=code, files={"firm.db": database}, language="sql", database="firm.db", **kw)  # noqa: E731
    bad = executor.run(job("SELECT ticker\nFROM securities\nWHERE sectr = 'Energy'"))
    assert bad.error["phase"] == "sql" and "no such column" in bad.error["message"] and bad.error["line"] == 1
    runaway = executor.run(
        job("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT COUNT(*) FROM c", limits=Limits(run_s=1.0, wall_s=5))
    )
    assert runaway.error["type"] == "TimeLimitExceeded"
    executor.run(job("DELETE FROM securities; SELECT COUNT(*) FROM securities"))
    assert sqlite3.connect(database).execute("SELECT COUNT(*) FROM securities").fetchone() == (3,)  # the source is never touched
    attach = executor.run(job("ATTACH DATABASE 'other.db' AS other"))
    assert attach.error is not None and "not authorized" in attach.error["message"]


def test_player_code_is_a_real_module(executor):
    code = (
        "from __future__ import annotations\nfrom dataclasses import dataclass\nimport pickle\nfrom pydantic import BaseModel\n\n"
        "@dataclass(frozen=True)\nclass Position:\n    ticker: str\n    shares: int\n\n"
        "class Trade(BaseModel):\n    ticker: str\n    parent: Trade | None = None\n\n"
        "trade = Trade(ticker='HLX', parent={'ticker': 'ORB'})\n"
        "print(pickle.loads(pickle.dumps(Position('HLX', 3))), trade.parent.ticker)\n"
    )
    result = executor.run(Job(code=code))
    assert result.status == "ok", result.error
    assert result.stdout.strip() == "Position(ticker='HLX', shares=3) ORB"
    assert [v["name"] for v in result.variables] == ["Position", "Trade", "trade"]  # imports are not listed


def test_support_files_and_packages_are_mounted(executor, tmp_path):
    (tmp_path / "vh").mkdir()
    (tmp_path / "vh" / "__init__.py").write_text("")
    (tmp_path / "vh" / "returns.py").write_text("def simple_return(a, b):\n    return (b - a) / a\n")
    (tmp_path / "export.csv").write_text("ticker,price\nHLX,102.5\n")
    files = {"vh/__init__.py": tmp_path / "vh" / "__init__.py", "vh/returns.py": tmp_path / "vh" / "returns.py", "export.csv": tmp_path / "export.csv"}
    code = "from vh.returns import simple_return\nimport csv\nrow = next(csv.DictReader(open('export.csv')))\nprint(simple_return(100, 110), row['ticker'])\n"
    result = executor.run(Job(code=code, files=files))
    assert result.status == "ok" and result.stdout.strip() == "0.1 HLX"


def test_plotly_figures_are_captured_without_a_browser(executor):
    code = "import plotly.graph_objects as go\nfig = go.Figure(go.Scatter(x=[1, 2, 3], y=[100, 104, 99]))\nfig.show()\n"
    result = executor.run(Job(code=code))
    assert result.status == "ok", result.error
    assert len(result.plotly) == 1 and result.plotly[0]["data"][0]["type"] == "scatter"


def test_processes_need_explicit_permission(executor):
    code = (
        "import multiprocessing as mp\n\ndef square(n):\n    return n * n\n\n"
        "with mp.get_context('fork').Pool(2) as pool:\n    print(pool.map(square, [2, 3]))\n"
    )
    denied = executor.run(Job(code=code))
    assert denied.error["type"] == "PermissionError"
    allowed = executor.run(Job(code=code, allow_processes=True))
    assert allowed.status == "ok" and allowed.stdout.strip() == "[4, 9]"


def test_player_written_tests_are_assessed_against_faulty_implementations(executor):
    checks = '''
from qcheck import check

@check("Sound")
def sound(s):
    s.expect_tests_pass()

@check("Catches a percentage")
def percent(s):
    s.expect_tests_catch("simple_return", lambda a, b: (b - a) / a * 100, "returns a percentage")
'''
    weak = "def simple_return(a, b):\n    return (b - a) / a\n\ndef test_flat():\n    assert simple_return(5, 5) == 0\n"
    result = executor.run(Job(code=weak, checks=checks))
    assert [c["passed"] for c in result.checks] == [True, False]
    strong = weak + "\ndef test_gain():\n    assert abs(simple_return(100, 110) - 0.1) < 1e-12\n"
    result = executor.run(Job(code=strong, checks=checks))
    assert all(c["passed"] for c in result.checks)


def test_pytest_runs_in_process(executor):
    code = (
        "import pytest\nopen('test_x.py', 'w').write('def test_a():\\n    assert 1 + 1 == 2\\n')\n"
        "print('exit', int(pytest.main(['-q', '-p', 'no:cacheprovider', 'test_x.py'])))\n"
    )
    result = executor.run(Job(code=code))
    assert result.status == "ok" and "exit 0" in result.stdout


def _prices_database(tmp_path, rows=5_000):
    import sqlite3

    path = tmp_path / "prices.db"
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE prices(day INTEGER PRIMARY KEY, close REAL)")
    connection.executemany("INSERT INTO prices VALUES (?, ?)", [(i, 100 + i / 100) for i in range(rows)])
    connection.execute("CREATE TABLE ledger(entry TEXT)")
    connection.commit()
    connection.close()
    return path


def test_large_sql_results_are_assessed_in_full(executor, tmp_path):
    database = _prices_database(tmp_path)
    checks = '''
from qcheck import check

@check("Every row")
def every_row(s):
    s.expect_result("SELECT day, close FROM prices ORDER BY day", ordered=True)
'''
    result = executor.run(Job(code="SELECT day, close FROM prices ORDER BY day", checks=checks,
                              files={"prices.db": database}, language="sql", database="prices.db"))
    assert result.checks[0]["passed"], result.checks[0]["message"]
    assert "5,000 rows" in result.stdout and "first 200" in result.stdout
    assert len(result.variables[0]["preview"]["rows"]) == 200  # the display stays small


def test_sql_transactions_behave_as_in_sqlite(executor, tmp_path):
    database = _prices_database(tmp_path, rows=10)
    checks = '''
from qcheck import check, expect

@check("State")
def state(s):
    rows = s.query("SELECT entry FROM ledger ORDER BY rowid").rows
    committed = s.query("SELECT entry FROM ledger ORDER BY rowid", committed=True).rows
    print_state = f"{rows}|{committed}|{s.in_transaction}"
    raise AssertionError(print_state)
'''
    def run(script):
        result = executor.run(Job(code=script, checks=checks, files={"prices.db": database}, language="sql", database="prices.db"))
        assert result.error is None, result.error
        return result.checks[0]["message"]

    # autocommit, then an explicit transaction that is rolled back: the first insert survives
    assert run("INSERT INTO ledger VALUES ('a'); BEGIN; INSERT INTO ledger VALUES ('b'); ROLLBACK;") == "[('a',)]|[('a',)]|False"
    # a committed transaction
    assert run("BEGIN; INSERT INTO ledger VALUES ('a'); INSERT INTO ledger VALUES ('b'); COMMIT;") == "[('a',), ('b',)]|[('a',), ('b',)]|False"
    # a transaction left open: the player's connection sees it, a second connection does not
    assert run("INSERT INTO ledger VALUES ('a'); BEGIN; INSERT INTO ledger VALUES ('b');") == "[('a',), ('b',)]|[('a',)]|True"


def test_sql_setup_script_builds_the_challenge_database(executor, tmp_path):
    setup = (
        "CREATE TABLE owners(entity TEXT, parent TEXT, share REAL);"
        "INSERT INTO owners VALUES ('Okafor Holdings', NULL, 1.0), ('Okafor Trust', 'Okafor Holdings', 0.6);"
    )
    checks = '''
from qcheck import check

@check("Household")
def household(s):
    s.expect_result(rows=[("Okafor Trust", "Okafor Holdings")], columns=["entity", "parent"])
'''
    # no database file at all: the setup alone creates the tables, and the reference copy has them too
    result = executor.run(Job(code="SELECT entity, parent FROM owners WHERE parent IS NOT NULL", checks=checks,
                              language="sql", setup_sql=setup))
    assert result.error is None and result.checks[0]["passed"], (result.error, result.checks)
    # on top of a mounted database
    database = _prices_database(tmp_path, rows=3)
    result = executor.run(Job(code="SELECT COUNT(*) AS n FROM prices JOIN owners ON 1 = 1", files={"prices.db": database},
                              language="sql", database="prices.db", setup_sql=setup))
    assert result.error is None and result.variables[0]["preview"]["rows"] == [[6]]


def test_data_science_libraries_work_in_the_sandbox(executor):
    code = (
        "import polars as pl, pyarrow as pa, seaborn as sns, pandas as pd, numpy as np\n"
        "frame = pl.DataFrame({'ticker': ['HLX', 'HLX', 'ORB'], 'value': [1.0, 2.0, 3.0]})\n"
        "totals = frame.group_by('ticker').agg(pl.col('value').sum()).sort('ticker')\n"
        "print(totals['value'].to_list())\n"
        "table = pa.table({'x': [1, 2]})\n"
        "sns.histplot(pd.Series(np.random.default_rng(1).normal(size=200)))\n"
        "frame.write_parquet('out.parquet')\nprint(pl.read_parquet('out.parquet').height)\n"
    )
    result = executor.run(Job(code=code))
    assert result.status == "ok", result.error
    assert result.stdout.split() == ["[3.0,", "3.0]", "3"] and len(result.figures) == 1


def test_player_code_does_not_inherit_the_harness_future_imports(executor):
    # In Python 3.12 annotations are evaluated eagerly unless the player asks otherwise.
    code = "def value(quantity: int) -> float:\n    return 1.0\n\nprint(value.__annotations__)\n"
    result = executor.run(Job(code=code))
    assert result.stdout.strip() == "{'quantity': <class 'int'>, 'return': <class 'float'>}"
    forward = executor.run(Job(code="def f(x: Missing) -> None:\n    pass\n"))
    assert forward.error is not None and forward.error["type"] == "NameError"


def test_explore_checks_can_see_a_provoked_error(executor):
    checks = '''
from qcheck import check

@check("provoked")
def e1(s):
    assert s.error is not None and s.error["type"] == "ZeroDivisionError"
'''
    result = executor.run(Job(code="ratio = 1 / 0\n", checks=checks, check_after_error=True))
    assert result.checks[0]["passed"], result.checks


def test_test_writing_checks_credit_only_sound_tests(executor):
    checks = '''
from qcheck import check

@check("Catches a percentage")
def percent(s):
    s.expect_tests_catch("simple_return", lambda a, b: (b - a) / a * 100, "returns a percentage")
'''
    # a test that fails on correct code must not count as catching anything
    always_fails = "def simple_return(a, b):\n    return (b - a) / a\n\ndef test_wrong():\n    assert simple_return(100, 110) == 10\n"
    result = executor.run(Job(code=always_fails, checks=checks))
    assert not result.checks[0]["passed"] and "None of your tests passes" in result.checks[0]["message"]
    # pytest.raises that does not raise is a failed test, not an aborted check
    code = (
        "import pytest\n\ndef simple_return(a, b):\n    return (b - a) / a\n\n"
        "def test_gain():\n    assert abs(simple_return(100, 110) - 0.1) < 1e-12\n\n"
        "def test_raises_on_zero():\n    with pytest.raises(ValueError):\n        simple_return(0, 1)\n"
    )
    result = executor.run(Job(code=code, checks=checks))
    assert result.checks[0]["passed"], result.checks[0]["message"]


def test_pytest_in_the_sandbox_ignores_the_backend_configuration(executor):
    code = (
        "import pytest\nopen('test_x.py', 'w').write('def test_a():\\n    assert 1 + 1 == 2\\n')\n"
        "pytest.main(['-p', 'no:cacheprovider', 'test_x.py'])\n"
    )
    result = executor.run(Job(code=code))
    assert "rootdir" in result.stdout and "backend" not in result.stdout.split("rootdir:")[1].splitlines()[0]


def test_checks_handle_numpy_and_pandas_values(executor):
    checks = '''
from qcheck import check, expect, short
import numpy as np, pandas as pd

@check("Equal arrays")
def arrays(s):
    expect.equal(s.call("double", np.array([1.0, np.nan])), np.array([2.0, np.nan]), what="double(...)")

@check("Wrong array")
def wrong(s):
    expect.equal(s.call("double", np.array([1.0, 2.0])), np.array([2.0, 5.0]), what="double(...)")

@check("No mutation")
def mutation(s):
    s.expect_no_mutation("double_in_place", np.array([1.0, 2.0]))

@check("Readable numbers")
def readable(s):
    raise AssertionError(short(np.float64(0.25)) + " | " + short(pd.Series([1.5, 2.5], index=["HLX", "ORB"])))
'''
    code = (
        "import numpy as np\n\ndef double(values):\n    return values * 2\n\n"
        "def double_in_place(values):\n    values *= 2\n    return values\n"
    )
    result = executor.run(Job(code=code, checks=checks))
    by_id = {c["id"]: c for c in result.checks}
    assert by_id["arrays"]["passed"], by_id["arrays"]["message"]
    assert not by_id["wrong"]["passed"] and "[2. 5.]" in by_id["wrong"]["message"]
    assert not by_id["mutation"]["passed"] and "changed the data" in by_id["mutation"]["message"]
    assert by_id["readable"]["message"] == "0.25 | Series of 2 (HLX: 1.5, ORB: 2.5)"


def test_charts_and_timestamps_can_be_checked(executor):
    checks = '''
from qcheck import check, expect, same, chart_title
import matplotlib.pyplot as plt
import pandas as pd

@check("Figure is still open for the checks")
def figure(s):
    ax = plt.gcf().axes[0]
    expect.equal(chart_title(ax), "Growth of 100")
    expect.equal(list(ax.lines[0].get_ydata()), [100.0, 104.0, 99.0])

@check("Timestamps compare")
def timestamps(s):
    expect.equal(s.var("start"), pd.Timestamp("2026-01-30"))
    expect.true(same(float("nan"), float("nan")), "nan")
'''
    code = (
        "import matplotlib.pyplot as plt\nimport pandas as pd\n"
        "start = pd.Timestamp('2026-01-30')\n"
        "fig, ax = plt.subplots()\nax.plot([100.0, 104.0, 99.0])\nax.set_title('Growth of 100')\n"
    )
    result = executor.run(Job(code=code, checks=checks))
    assert all(c["passed"] for c in result.checks), [c["message"] for c in result.checks]
    assert len(result.figures) == 1


def test_sql_can_be_rerun_on_changed_data(executor, tmp_path):
    database = _prices_database(tmp_path, rows=10)
    checks = '''
from qcheck import check

@check("Hidden check", hidden=True, feedback="Your query must work on any day's prices, not only today's.")
def changed(s):
    s.expect_rerun("UPDATE prices SET close = close * 2 WHERE day = 9;",
                   "SELECT MAX(close) AS top FROM prices")
'''
    honest = executor.run(Job(code="SELECT MAX(close) AS top FROM prices", checks=checks,
                              files={"prices.db": database}, language="sql", database="prices.db"))
    assert honest.checks[0]["passed"], honest.checks[0]["message"]
    hardcoded = executor.run(Job(code="SELECT 100.09 AS top", checks=checks,
                                 files={"prices.db": database}, language="sql", database="prices.db"))
    assert not hardcoded.checks[0]["passed"]


def test_sql_setup_errors_and_locks_are_reported_cleanly(executor, tmp_path):
    broken = executor.run(Job(code="SELECT 1", language="sql", setup_sql="CREATE TABLE t(x INT); INSERT INTO nowhere VALUES (1);"))
    assert broken.status == "error" and broken.error["type"] == "SetupError"
    checks = '''
from qcheck import check

@check("Committed view")
def committed(s):
    s.query("SELECT COUNT(*) FROM ledger", committed=True)
'''
    database = _prices_database(tmp_path, rows=3)
    result = executor.run(Job(code="BEGIN EXCLUSIVE; INSERT INTO ledger VALUES ('a');", checks=checks,
                              files={"prices.db": database}, language="sql", database="prices.db"))
    check = result.checks[0]
    assert not check["passed"] and check["kind"] == "fail" and "exclusive transaction open" in check["message"]


def test_checks_can_run_after_a_failed_script(executor, tmp_path):
    database = _prices_database(tmp_path, rows=3)
    checks = '''
from qcheck import check, expect

@check("Nothing half-done")
def atomic(s):
    expect.true(s.error is not None, "the script should fail")
    rows = s.query("SELECT COUNT(*) FROM ledger", committed=True).rows
    expect.equal(rows[0][0], 0, what="committed ledger rows")
'''
    script = "BEGIN;\nINSERT INTO ledger VALUES ('debit');\nINSERT INTO nowhere VALUES (1);\nCOMMIT;"
    result = executor.run(Job(code=script, checks=checks, files={"prices.db": database}, language="sql",
                              database="prices.db", check_after_error=True))
    assert result.error is not None and result.checks[0]["passed"], result.checks


def test_tolerances_estimates_randomness_and_findings(executor):
    checks = '''
import math
import numpy as np
from qcheck import check, expect

@check("Money to the cent")
def money(s):
    expect.close(s.var("fee"), 1234.565, kind="money", what="fee")

@check("A rate to the basis point is not enough")
def rate(s):
    expect.close(s.var("rate"), 0.0425, kind="rate", what="rate")

@check("Monte Carlo within standard errors")
def estimate(s):
    draws = s.call("simulate", 40_000, rng=np.random.default_rng(1))
    expect.estimate(np.mean(draws), 0.0, se=1 / math.sqrt(40_000), what="mean of simulate(40_000)")

@check("A biased simulation is caught")
def biased(s):
    draws = s.call("simulate_biased", 40_000, rng=np.random.default_rng(1))
    expect.estimate(np.mean(draws), 0.0, se=1 / math.sqrt(40_000), what="mean of simulate_biased(40_000)")

@check("Reproducible")
def reproducible(s):
    s.expect_reproducible("simulate", 10)

@check("Global state is not reproducible")
def global_state(s):
    s.expect_reproducible("simulate_global", 10)

@check("Detects global randomness")
def detects(s):
    expect.true(s.uses_global_random(within="simulate_global"), "should detect np.random.normal")
    expect.true(not s.uses_global_random(within="simulate"), "rng.normal is fine")

@check("Findings shape")
def findings(s):
    found = s.findings({"sharpe": "number", "significant": "bool", "verdict": ("skill", "luck", "unclear"), "limitations": "text"})
    expect.close(found["sharpe"], 0.42, tol=0.005, what="FINDINGS['sharpe']")

@check("Findings with a thin limitation")
def thin(s):
    s.findings({"sharpe": "number", "significant": "bool", "verdict": ("skill", "luck", "unclear"), "limitations": "text"}, variable="THIN")
'''
    code = (
        "import numpy as np\n"
        "fee = 1234.5649\nrate = 0.04251\n"
        "def simulate(n, rng):\n    return rng.normal(0.0, 1.0, n)\n"
        "def simulate_biased(n, rng):\n    return rng.normal(0.05, 1.0, n)\n"
        "def simulate_global(n, rng):\n    return np.random.normal(0.0, 1.0, n)\n"
        "FINDINGS = {'sharpe': np.float64(0.4213), 'significant': np.bool_(False), 'verdict': 'unclear',\n"
        "            'limitations': 'Three years of monthly returns is too short to separate skill from luck at this volatility.'}\n"
        "THIN = dict(FINDINGS, limitations='Short sample.')\n"
    )
    result = executor.run(Job(code=code, checks=checks))
    by_id = {c["id"]: c for c in result.checks}
    assert by_id["money"]["passed"], by_id["money"]["message"]
    assert not by_id["rate"]["passed"]
    assert by_id["estimate"]["passed"], by_id["estimate"]["message"]
    assert not by_id["biased"]["passed"] and "standard errors" in by_id["biased"]["message"]
    assert by_id["reproducible"]["passed"], by_id["reproducible"]["message"]
    assert not by_id["global_state"]["passed"] and "same seed" in by_id["global_state"]["message"]
    assert by_id["detects"]["passed"], by_id["detects"]["message"]
    assert by_id["findings"]["passed"], by_id["findings"]["message"]
    assert not by_id["thin"]["passed"] and "own words" in by_id["thin"]["message"]


def test_long_strings_show_where_they_differ(executor):
    checks = '''
from qcheck import check, expect

@check("Letter line")
def line(s):
    expect.equal(s.var("line"), "Pellow Instruments: price return +17.1%, total return +20.5%, 8,000 shares worth GBP 109,600.00", what="line")
'''
    code = "line = 'Pellow Instruments: price return 17.1%, total return +20.5%, 8,000 shares worth GBP 109,600.00'\n"
    result = executor.run(Job(code=code, checks=checks))
    message = result.checks[0]["message"]
    assert "character 34" in message and "price return +17.1%" in message and "price return 17.1%, total" in message, message


def test_scipy_draws_without_a_random_state_count_as_global(executor):
    checks = '''
from qcheck import check, expect

@check("Detects scipy global draws")
def detects(s):
    expect.true(s.uses_global_random(within="global_draws"), "stats.norm.rvs(size=...) uses the global generator")
    expect.true(not s.uses_global_random(within="seeded_draws"), "random_state=rng is fine")
'''
    code = (
        "from scipy import stats\n"
        "def global_draws(n):\n    return stats.norm.rvs(size=n)\n"
        "def seeded_draws(n, rng):\n    return stats.norm.rvs(size=n, random_state=rng)\n"
    )
    result = executor.run(Job(code=code, checks=checks))
    assert result.checks[0]["passed"], result.checks[0]["message"]


def test_drawing_from_the_given_rng_is_not_a_mutation(executor):
    checks = '''
import numpy as np
from qcheck import check

@check("Using rng is fine")
def uses_rng(s):
    s.expect_no_mutation("noisy", np.array([1.0, 2.0]), np.random.default_rng(1))

@check("Changing the data is still caught")
def changes(s):
    s.expect_no_mutation("noisy_in_place", np.array([1.0, 2.0]), rng=np.random.default_rng(1))
'''
    code = (
        "def noisy(values, rng):\n    return values + rng.normal(size=values.shape)\n"
        "def noisy_in_place(values, rng):\n    values += rng.normal(size=values.shape)\n    return values\n"
    )
    result = executor.run(Job(code=code, checks=checks))
    by_id = {c["id"]: c for c in result.checks}
    assert by_id["uses_rng"]["passed"], by_id["uses_rng"]["message"]
    assert not by_id["changes"]["passed"]


def test_research_helpers_lookahead_reports_and_backtests(executor):
    checks = '''
import numpy as np, pandas as pd
from qcheck import check, expect, backtest, walk_forward_splits, figure_appears

def prices():
    rng = np.random.default_rng(3)
    dates = pd.bdate_range("2025-01-01", periods=120)
    return pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.01, (120, 3)), axis=0)), index=dates, columns=list("ABC"))

@check("A trailing signal passes")
def clean(s):
    s.expect_no_lookahead("momentum", prices(), 20)

@check("A centred signal is caught")
def leaky(s):
    s.expect_no_lookahead("centred", prices(), 20)

def books():
    when = pd.to_datetime(["2025-01-20", "2025-03-03", "2025-04-14", "2025-05-26"])
    return pd.DataFrame({"published_on": when, "book": [50.0, 52.0, 55.0, 51.0]})

@check("A monthly signal from daily prices is compared")
def monthly_clean(s):
    s.expect_no_lookahead("monthly", prices(), 1)

@check("A monthly signal that peeks is caught")
def monthly_leaky(s):
    s.expect_no_lookahead("monthly_peek", prices(), 1)

@check("Fundamentals are cut at their publication date")
def books_clean(s):
    s.expect_no_lookahead("book_to_price", prices(), books(), cut={0: "published_on"})

@check("Using a book value before it was published is caught")
def books_leaky(s):
    s.expect_no_lookahead("book_to_price_peek", prices(), books(), cut={0: "published_on"})

@check("Report sections and figures")
def report(s):
    s.report(["Method", "Results", "Limitations"], min_words=5)
    s.expect_figures_reported({"Sharpe": 0.4213, "return": 0.0567, "AUM": 1234567.0})

@check("A section named like the title")
def titled(s):
    s.report(["Model", "Limitations"], path="model.md", min_words=5)
    expect.true(figure_appears("a rate of 1.2e-05 a day", 1.2e-5) and figure_appears("about 3.4 × 10^-4", 0.00034)
                and not figure_appears("1.2e-05", 1.3e-5), "scientific notation")

@check("Report missing a figure")
def wrong_figure(s):
    s.expect_figures_reported({"Sharpe": 0.52})

@check("Reference backtest and splits")
def reference(s):
    p = prices()
    r = p.pct_change().dropna()
    w = pd.DataFrame(1 / 3, index=r.index, columns=r.columns)
    out = backtest(w, r, cost_bps=10)
    expect.close(out["gross"].iloc[5], r.iloc[5].mean(), kind="closed_form", what="equal-weight gross return")
    expect.true(out["gross"].iloc[0] == 0 and out["net"].iloc[1] < out["gross"].iloc[1], "weights earn from the next day, which pays the cost of buying in")
    expect.close(out["turnover"].iloc[1], 1.0, kind="closed_form", what="turnover when the portfolio is bought")
    drifted = (1 / 3) * (1 + r.iloc[1]) / (1 + out["net"].iloc[1])
    expect.close(out["turnover"].iloc[2], float((1 / 3 - drifted).abs().sum()), kind="closed_form", what="daily rebalancing trades back the drift")
    # Buy and hold: one decision, no costs, grows like the shares bought
    first = backtest(w.iloc[:1], r)
    bought = ((1 + r.iloc[1:]).prod() / 3).sum()
    expect.close(float((1 + first["net"]).prod()), float(bought), kind="closed_form", what="buy and hold")
    no_cost_drift = (1 / 3) * (1 + r.iloc[1]) / (1 + first["net"].iloc[1])
    expect.true(np.allclose(first["held"].iloc[2].to_numpy(), no_cost_drift.to_numpy(), rtol=0, atol=1e-12), "weights drift between rebalances")
    # Monthly decisions take effect the next day, not the next month; cash earns the risk-free rate
    month_ends = r.groupby(r.index.to_period("M")).tail(1).index
    half = pd.DataFrame({"A": 0.5}, index=month_ends)
    rf = pd.Series(0.0002, index=r.index)
    monthly = backtest(half, r, risk_free=rf)
    after = r.index.get_loc(month_ends[0]) + 1
    expect.close(monthly["held"]["A"].iloc[after], 0.5, kind="closed_form", what="the day after the first month end")
    expect.close(monthly["gross"].iloc[after], 0.5 * r["A"].iloc[after] + 0.5 * 0.0002, kind="closed_form", what="cash earns the risk-free rate")
    excess = monthly["net"] - rf
    expect.close(monthly["sharpe"], float(excess.mean() / excess.std(ddof=1) * np.sqrt(252)), kind="closed_form", what="excess-return Sharpe")
    splits = walk_forward_splits(r.index, train=60, test=20)
    expect.true(len(splits) == 2 and splits[0][1][0] > splits[0][0][-1], "test follows train")
    expect.true(figure_appears("costs 12.5 bp", 12.5) and not figure_appears("about 0.43", 0.4213), "precision rule")
'''
    code = (
        "import pandas as pd\n"
        "def momentum(prices, window):\n    return prices.pct_change(window)\n"
        "def centred(prices, window):\n    return prices.rolling(window, center=True).mean() / prices - 1\n"
        "def monthly(prices, n):\n    return prices.resample('ME').last().pct_change(n)\n"
        "def monthly_peek(prices, n):\n    return prices.resample('ME').last().pct_change(n).shift(-1)\n"
        "def book_to_price(prices, books):\n"
        "    book = books.set_index('published_on')['book'].reindex(prices.index, method='ffill')\n"
        "    return book / prices['A']\n"
        "def book_to_price_peek(prices, books):\n    return books['book'].iloc[-1] / prices['A']\n"
        "report = '''# Momentum study\\n\\n## Method\\nTwelve-month momentum, rebalanced monthly, ranked within sectors.\\n\\n"
        "## Results\\nThe Sharpe ratio was 0.42 and the annual return 5.67%, on AUM of USD 1,234,567.\\n\\n"
        "## Limitations\\nThree years is short and the costs are estimates, not fills.\\n'''\n"
        "open('report.md', 'w').write(report)\n"
        "open('model.md', 'w').write('# Model risk report\\n\\n## 1. Model\\nA GARCH model fitted by maximum likelihood to daily returns.\\n\\n"
        "## Limitations\\nOne market, three years, and parameters that drift.\\n')\n"
    )
    result = executor.run(Job(code=code, checks=checks))
    by_id = {c["id"]: c for c in result.checks}
    assert by_id["clean"]["passed"], by_id["clean"]["message"]
    assert not by_id["leaky"]["passed"] and "look-ahead" in by_id["leaky"]["message"]
    assert by_id["monthly_clean"]["passed"], by_id["monthly_clean"]["message"]
    assert not by_id["monthly_leaky"]["passed"] and "look-ahead" in by_id["monthly_leaky"]["message"]
    assert by_id["books_clean"]["passed"], by_id["books_clean"]["message"]
    assert not by_id["books_leaky"]["passed"] and "look-ahead" in by_id["books_leaky"]["message"]
    assert by_id["report"]["passed"], by_id["report"]["message"]
    assert not by_id["wrong_figure"]["passed"] and "Sharpe" in by_id["wrong_figure"]["message"]
    assert by_id["reference"]["passed"], by_id["reference"]["message"]
    assert by_id["titled"]["passed"], by_id["titled"]["message"]
    documents = {d["name"]: d for d in result.documents}
    assert "report.md" in documents and "Limitations" in documents["report.md"]["text"]


# ---------------------------------------------------------------------------- the same on every platform


def test_cpu_time_limit_stops_a_busy_run_with_a_clear_message(executor):
    # The in-process timer is set far out of the way, so it is the operating system's CPU limit that acts.
    limits = Limits(run_s=60.0, cpu_s=2, wall_s=30.0)
    result = executor.run(Job(code="while True:\n    pass\n", limits=limits))
    assert result.status == "timeout" and result.error["type"] == "TimeLimitExceeded"
    assert "processor time" in result.error["message"]


def test_text_is_utf8_whatever_the_platform(executor):
    code = (
        "text = 'sigma σ, pound £, euro €, ≥'\n"
        "print(text)\n"
        "open('note.txt', 'w').write(text)\n"
        "back = open('note.txt').read()\n"
        "print(back == text, len(open('note.txt', 'rb').read()))\n"
    )
    result = executor.run(Job(code=code))
    assert result.status == "ok", result.error
    first, second = result.stdout.strip().splitlines()
    assert first == "sigma σ, pound £, euro €, ≥"
    assert second == f"True {len(first.encode('utf-8'))}"


def test_asyncio_runs_but_the_network_stays_closed(executor):
    code = (
        "import asyncio, socket\n"
        "async def work(n):\n    await asyncio.sleep(0.01)\n    return n * 2\n"
        "async def main():\n    return await asyncio.gather(work(1), work(2), work(3))\n"
        "print(asyncio.run(main()))\n"
        "try:\n    socket.create_connection(('127.0.0.1', 9), timeout=1)\nexcept PermissionError:\n    print('closed')\n"
    )
    result = executor.run(Job(code=code))
    assert result.status == "ok", result.error
    assert result.stdout.split() == ["[2,", "4,", "6]", "closed"]


def test_a_pool_works_with_the_main_guard_and_with_top_level_code(executor):
    # Top-level calls and the guarded block both appear in the code; workers must not re-run the former.
    code = (
        "import multiprocessing\nimport os\n\n"
        "print('start')\n\n"
        "def where(n):\n    return n * n, os.getpid()\n\n"
        "if __name__ == '__main__':\n"
        "    with multiprocessing.get_context('fork').Pool(2) as pool:\n"
        "        squares = [r[0] for r in pool.map(where, [1, 2, 3])]\n"
        "    print(squares)\n"
    )
    result = executor.run(Job(code=code, allow_processes=True))
    assert result.status == "ok", result.error
    assert result.stdout.split() == ["start", "[1,", "4,", "9]"]


def test_asyncio_sleep_never_returns_early(executor):
    # Python 3.12 on Windows times asyncio with a 15.6 ms clock unless the harness gives the loop a precise one.
    code = (
        "import asyncio, time\n"
        "async def main():\n"
        "    taken = []\n"
        "    for _ in range(12):\n"
        "        start = time.perf_counter()\n"
        "        await asyncio.sleep(0.03)\n"
        "        taken.append(time.perf_counter() - start)\n"
        "    return min(taken)\n"
        "shortest = asyncio.run(main())\n"
        "print(shortest >= 0.029, round(shortest, 4))\n"
    )
    result = executor.run(Job(code=code))
    assert result.status == "ok", result.error
    assert result.stdout.split()[0] == "True", result.stdout
