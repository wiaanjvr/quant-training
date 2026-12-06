def e1_boss_policy(systems):
    if not isinstance(systems,list) or not systems: raise ValueError("systems required")
    allowed={"rules","learned","generative","deep_learning"}; rows=[]
    for row in systems:
        if not isinstance(row,dict) or row.get("mechanism") not in allowed or not row.get("name"): raise ValueError("named mechanism required")
        rows.append({"name":row["name"],"mechanism":row["mechanism"],"authority":"research_support",
                     "baseline":"current_process","prohibited":["client recommendation","trade execution"]})
    return {"inventory":rows,"decision":"human-owned controlled pilot","limitations":"capability and speed do not establish future accuracy or client suitability"}
