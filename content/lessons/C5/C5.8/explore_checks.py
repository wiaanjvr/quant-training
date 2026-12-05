from qcheck import check, expect


def policy(s):
    p = s.var("policy")
    return p if isinstance(p, dict) else {}


@check("A 5% band, back to the targets")
def e1(s):
    p = policy(s)
    expect.true(p.get("kind") == "band" and abs(float(p.get("band", 0)) - 0.05) < 1e-12 and p.get("to") == "target"
                and s.var("model") == "balanced", "Set policy to a 5% band traded to the targets for the balanced model.")


@check("The same band, traded to its edge")
def e2(s):
    p = policy(s)
    expect.true(p.get("kind") == "band" and abs(float(p.get("band", 0)) - 0.05) < 1e-12 and p.get("to") == "edge"
                and s.var("model") == "balanced", "Set \"to\": \"edge\" with the 5% band, balanced model.")


@check("Dear trading")
def e3(s):
    p = policy(s)
    expect.true(float(s.var("cost_bps")) >= 50 and p.get("kind") == "calendar" and p.get("every") == "M",
                "Set cost_bps = 50 with monthly calendar rebalancing.")


@check("The growth model's band")
def e4(s):
    p = policy(s)
    expect.true(s.var("model") == "growth" and p.get("kind") == "band" and abs(float(p.get("band", 0)) - 0.05) < 1e-12,
                "Set model = \"growth\" with a 5% band.")
