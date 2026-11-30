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


def test_subprocesses_are_blocked(executor):
    result = executor.run(Job(code="import os\nos.system('echo escaped')\n"))
    assert result.status == "error" and result.error["type"] == "PermissionError"
    assert "escaped" not in result.stdout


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
