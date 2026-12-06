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

def compare_prompt_versions(candidate, baseline, held_out_count):
    if not isinstance(candidate,dict) or not isinstance(baseline,dict): raise ValueError("prompt versions must be mappings")
    if not isinstance(held_out_count,int) or isinstance(held_out_count,bool) or held_out_count<=0: raise ValueError("positive held-out count required")
    required={"version","role","context","task","constraints","format"}
    valid=required<=set(candidate) and required<=set(baseline)
    return {"valid_contract":valid,"held_out_count":held_out_count,"candidate_version":candidate.get("version"),
            "baseline_version":baseline.get("version"),"promotion":valid and candidate.get("version")!=baseline.get("version"),
            "limitations":"one prompt change is evidence only on the declared held-out task"}
