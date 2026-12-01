from qcheck import check, expect

HOLDERS = {"OFT", "OET", "ADZ", "IKG", "RPS", "LFN", "LES", "HFO", "HVL"}
NOT_HOLDERS = {"OKF", "LLI", "MBP", "LDQ", "HRT"}


def first_column(s):
    if s.result is None or not s.result.rows:
        return set()
    return {row[0] for row in s.result.rows}


def has_ridgeway_share(s):
    """True if some row mentions RPS together with a share of 0.45 (or 45 per cent)."""
    for row in s.result.rows if s.result is not None else []:
        if "RPS" in row and any(isinstance(v, float) and (abs(v - 0.45) < 1e-9 or abs(v - 45) < 1e-6) for v in row):
            return True
    return False


@check("EXISTS lists the entities that hold an account (or NOT EXISTS, those that hold none)")
def e1(s):
    expect.true(first_column(s) in (HOLDERS, NOT_HOLDERS) and s.sql_uses("exists"), "Use EXISTS on entity_accounts.")


@check("The recursive walk reaches every Okafor entity, the Ridgeway SPV at 0.45")
def e2(s):
    expect.true(
        s.result is not None and len(s.result) == 8 and has_ridgeway_share(s) and s.sql_uses("union all"),
        "Write the recursive walk from OKF with UNION ALL.",
    )


@check("UNION drops one of the two routes to Ikenga Capital")
def e3(s):
    expect.true(
        s.result is not None and len(s.result) == 7 and has_ridgeway_share(s) and not s.sql_uses("union all"),
        "Change UNION ALL to UNION in the walk.",
    )


@check("With a loop in the register, the path check keeps the walk finite and right")
def e4(s):
    loop = s.query("SELECT COUNT(*) FROM ownership WHERE owner_id = 'RPS' AND owned_id = 'ADZ'").rows[0][0]
    expect.true(
        loop == 1 and s.sql_uses("instr") and s.result is not None and len(s.result) == 8 and has_ridgeway_share(s),
        "Insert the loop, then add the path check to the walk.",
    )
