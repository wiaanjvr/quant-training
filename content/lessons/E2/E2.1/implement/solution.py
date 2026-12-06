def build_prompt(version, source, audience):
    for field,value in (("version",version),("source",source),("audience",audience)):
        if not isinstance(value,str) or not value.strip(): raise ValueError(f"{field} must be non-empty text")
    return {"version":version,"role":"research drafter","context":source,"audience":audience,
            "task":"summarise material changes","constraints":["use supplied evidence","abstain when absent"],
            "format":["claim","evidence","source"]}
