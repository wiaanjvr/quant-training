import ast

from qcheck import check, expect


def _yields(s):
    yields = s.var("earnings_yields")
    expect.true(isinstance(yields, dict), "`earnings_yields` should still be the dict of ticker to earnings yield")
    return yields


def _rejected_tickers(s):
    rejected = s.var("rejected")
    expect.true(isinstance(rejected, list), "`rejected` should be a list")
    tickers = set()
    for item in rejected:
        if isinstance(item, (tuple, list)) and item:
            tickers.add(item[0])
        elif isinstance(item, dict):
            tickers.add(item.get("ticker"))
        else:
            tickers.add(item)
    return tickers


@check("a bad row no longer ends the run")
def e1(s):
    yields = _yields(s)
    expect.true(
        "DNP" in yields and "QLN" in yields,
        "the rows after the first bad one should now be screened: move the try and except inside the loop",
    )


@check("the handler names what it expects and records what it rejects")
def e2(s):
    tickers = _rejected_tickers(s)
    expect.true(
        {"OKG", "HLD", "VRC"} <= tickers,
        "`rejected` should hold one (ticker, reason) entry for each of OKG, HLD and VRC",
    )
    bare = any(isinstance(node, ast.ExceptHandler) and node.type is None for node in ast.walk(s.tree))
    expect.true(not bare, "replace the bare `except:` with one that names the exceptions you expect")


@check("a negative price is refused by your own rule")
def e3(s):
    yields = _yields(s)
    tickers = _rejected_tickers(s)
    expect.true("KSC" not in yields, "KSC should no longer have an earnings yield")
    expect.true("KSC" in tickers, "KSC should be in `rejected`, with the reason your rule raised")
