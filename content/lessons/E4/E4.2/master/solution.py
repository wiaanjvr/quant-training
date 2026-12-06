from math import isfinite

def analyze_e4_2_master(invocation):
    """Validate and execute one least-privilege analytical tool call."""
    if not isinstance(invocation, dict):
        raise ValueError("invocation must be a dictionary")
    required = {"tool","units","source_id","args","operation_allowed"}
    if not required <= invocation.keys():
        raise ValueError("invocation is incomplete")
    if invocation["operation_allowed"] is not True:
        return {"tool": invocation["tool"], "result": None, "units": invocation["units"],
                "source_id": invocation["source_id"], "status": "blocked", "reason": "operation is not allowed"}
    if invocation["units"] != "GBP_m":
        return {"tool": invocation["tool"], "result": None, "units": invocation["units"],
                "source_id": invocation["source_id"], "status": "blocked", "reason": "unexpected units"}
    args, specs = invocation["args"], {"operating_margin":("operating_profit_m","revenue_m"),
                                      "debt_to_equity":("net_debt_m","equity_m")}
    if invocation["tool"] not in specs or not isinstance(args, dict) or set(args) != set(specs[invocation["tool"]]):
        return {"tool": invocation["tool"], "result": None, "units": invocation["units"],
                "source_id": invocation["source_id"], "status": "blocked", "reason": "invalid tool contract"}
    values=[]
    for value in args.values():
        if isinstance(value, bool) or not isinstance(value, (int,float)) or not isfinite(float(value)):
            raise ValueError("tool numbers must be finite")
        values.append(float(value))
    numerator, denominator = values[0], values[1]
    if denominator == 0:
        return {"tool": invocation["tool"], "result": None, "units": invocation["units"],
                "source_id": invocation["source_id"], "status": "blocked", "reason": "zero denominator"}
    return {"tool": invocation["tool"], "result": numerator / denominator, "units": "ratio",
            "source_id": invocation["source_id"], "status": "executed",
            "reason": "validated typed tool call"}
