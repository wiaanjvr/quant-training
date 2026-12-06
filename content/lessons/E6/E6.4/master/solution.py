from math import isfinite

def assess_e6_4(transcript):
    """Structure transcript substance, tone and reviewable meeting actions."""
    if not isinstance(transcript,dict) or not {"company_id","turns","as_of","sensitivity"} <= transcript.keys():
        raise ValueError("transcript contract is incomplete")
    if transcript["sensitivity"] not in {"public","confidential"}:
        raise ValueError("sensitivity is invalid")
    out={"reported":[],"guidance":[],"tone":[],"actions":[]}; unsupported=[]
    for turn in transcript["turns"]:
        required={"speaker","timestamp_s","kind","text","value","unit","source_start_s","source_end_s"}
        if not isinstance(turn,dict) or not required <= turn.keys():
            raise ValueError("turn contract is incomplete")
        base={"speaker":turn["speaker"],"timestamp_s":turn["timestamp_s"],"text":turn["text"]}
        valid_range=turn["source_start_s"] <= turn["timestamp_s"] <= turn["source_end_s"]
        if turn["kind"] in {"reported","guidance"}:
            numeric=isinstance(turn["value"],(int,float)) and not isinstance(turn["value"],bool) and isfinite(float(turn["value"]))
            if not numeric or not turn["unit"] or not valid_range:
                unsupported.append(turn["timestamp_s"])
            else:
                item=dict(base,value=turn["value"],unit=turn["unit"])
                out[turn["kind"]].append(item)
        elif turn["kind"]=="tone":
            if not turn["text"].strip() or not valid_range: unsupported.append(turn["timestamp_s"])
            else: out["tone"].append(base)
        elif turn["kind"]=="action":
            if not turn.get("owner") or not turn.get("due_day") or not valid_range:
                unsupported.append(turn["timestamp_s"])
            else: out["actions"].append(dict(base,owner=turn["owner"],due_day=turn["due_day"]))
        else:
            raise ValueError("unknown turn kind")
    return {"reported":out["reported"],"guidance":out["guidance"],"tone":out["tone"],
            "actions":out["actions"],"unsupported":sorted(set(unsupported)),
            "privacy_label":transcript["sensitivity"],"review_required":bool(unsupported) or transcript["sensitivity"]=="confidential"}
