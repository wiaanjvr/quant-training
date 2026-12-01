import ast
import inspect

from qcheck import check, expect


@check("the limit lives in one named constant, and moving it moves both rules")
def e1(s):
    expect.close(s.var("MAX_POSITION_WEIGHT"), 0.25, what="MAX_POSITION_WEIGHT")
    expect.true(
        s.call("is_overweight", 0.22) is False and s.call("is_overweight", 0.26) is True,
        "`is_overweight` should now use the 25% limit",
    )
    expect.close(s.call("excess_weight", 0.30), 0.05, tol=1e-9, what="excess_weight(0.30)")
    for name in ("is_overweight", "excess_weight"):
        literals = [
            node.value
            for node in ast.walk(s.function_node(name))
            if isinstance(node, ast.Constant) and isinstance(node.value, float) and node.value in (0.2, 0.25)
        ]
        expect.true(not literals, f"`{name}` still has the limit written as a number: use the constant")


@check("the boundary cases were added and the tidy version was repaired")
def e2(s):
    cases = s.var("CASES")
    expect.true(1_000_000 in cases and 5_000_000 in cases, "add both boundary values to CASES")
    original, tidy = s.fn("fee_rate"), s.fn("fee_rate_tidy")
    grid = [-1, 0, 1, 999_999.99, 1_000_000, 1_000_000.01, 4_999_999.99, 5_000_000, 5_000_000.01, 80_000_000]
    expected = [0.0, 0.0, 0.0100, 0.0100, 0.0075, 0.0075, 0.0075, 0.0050, 0.0050, 0.0050]
    for value, rate in zip(grid, expected):
        expect.close(original(value), rate, what=f"fee_rate({value}), the original, which should be left alone")
        expect.close(tidy(value), rate, what=f"fee_rate_tidy({value})")


@check("the linter has nothing left to report about tot")
def e3(s):
    from houselint import lint  # noqa: PLC0415 - the linter lives in the player's workspace

    findings = s.var("findings")
    expect.true(isinstance(findings, list) and not findings, "`findings` should be an empty list")
    function = s.fn("tot")
    expect.equal(lint(inspect.getsource(function)), [], what="lint(inspect.getsource(tot))")
    expect.close(function([120.0, 80.0, 45.5]), 245.5, what="tot([120.0, 80.0, 45.5])")
    expect.close(function([120.0, 80.0, 45.5], 50), 200.0, what="tot([120.0, 80.0, 45.5], 50)")
