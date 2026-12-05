import math


def e3_p1_part2(records):
    if not isinstance(records,(list,tuple)) or not records:
        raise ValueError("records must be a non-empty list")
    scores=[]
    names=[]
    for record in records:
        if not isinstance(record,dict):
            raise ValueError("each record must be a dictionary")
        name=record.get("name")
        score=record.get("score")
        if not isinstance(name,str) or not name.strip():
            raise ValueError("a non-empty name is required")
        if isinstance(score,bool) or not isinstance(score,(int,float)) or not math.isfinite(float(score)) or not 0 <= score <= 1:
            raise ValueError("scores must be finite numbers between 0 and 1")
        scores.append(float(score))
        if score >= 0.70:
            names.append(name)
    mean_score = sum(scores) / len(scores)
    return {
        "count": len(records),
        "mean_score": mean_score,
        "ordered_names": names,
        "reviewed": True,
        "baseline_gap": mean_score - 0.70,
        "limitations": "Historical performance is not proof of future results; costs, implementation and changing conditions remain uncertain.",
    }
