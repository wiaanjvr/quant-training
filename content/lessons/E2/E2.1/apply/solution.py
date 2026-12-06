def build_prompt(version, source, audience):
    for field,value in (("version",version),("source",source),("audience",audience)):
        if not isinstance(value,str) or not value.strip(): raise ValueError(f"{field} must be non-empty text")
    return {"version":version,"role":"research drafter","context":source,"audience":audience,
            "task":"summarise material changes","constraints":["use supplied evidence","abstain when absent"],
            "format":["claim","evidence","source"]}

def render_release_prompts(releases, audience):
    if not isinstance(releases,list) or not releases: raise ValueError("non-empty releases required")
    out=[]
    for row in releases:
        if not isinstance(row,dict) or "release_id" not in row: raise ValueError("release_id required")
        out.append({"release_id":row["release_id"],"prompt":build_prompt(row.get("version",""),row.get("source",""),audience)})
    return {"prompts":out,"baseline_version":"current_house_prompt","evaluation":"fixed held-out releases"}
