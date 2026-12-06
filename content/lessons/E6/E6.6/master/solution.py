from operator import ge, le, lt, gt, eq

OPS={">=":ge,"<=":le,"<":lt,">":gt,"==":eq}

def assess_e6_6(screen):
    """Apply a whitelisted natural-language screen in deterministic code."""
    if not isinstance(screen,dict) or not {"request","allowed_fields","companies","as_of"} <= screen.keys():
        raise ValueError("screen contract is incomplete")
    criteria=screen["request"]
    if not isinstance(criteria,list) or not criteria: raise ValueError("criteria must be non-empty")
    for rule in criteria:
        if not isinstance(rule,dict) or not {"field","operator","value"} <= rule.keys():
            raise ValueError("criterion contract is incomplete")
        if rule["field"] not in screen["allowed_fields"] or rule["operator"] not in OPS:
            raise ValueError("criterion field or operator is not allowed")
    passed=[]; failed={}; excluded=[]
    explanations=[]
    for company in screen["companies"]:
        if not isinstance(company,dict) or "id" not in company or "as_of" not in company or "permitted" not in company:
            raise ValueError("company contract is incomplete")
        if not company["permitted"] or company["as_of"] > screen["as_of"]:
            excluded.append(company["id"]); continue
        company_failed=[]
        for rule in criteria:
            if rule["field"] not in company:
                raise ValueError("company is missing screened field")
            result=OPS[rule["operator"]](company[rule["field"]],rule["value"])
            reason=f'{rule["field"]} {company[rule["field"]]} {rule["operator"]} {rule["value"]}: {"pass" if result else "fail"}'
            explanations.append({"company_id":company["id"],"explanation":reason})
            if not result: company_failed.append(rule["field"])
        if company_failed: failed[company["id"]]=company_failed
        else: passed.append(company["id"])
    return {"criteria":criteria,"passed_ids":sorted(passed),"failed":dict(sorted(failed.items())),
            "excluded_ids":sorted(excluded),"explanations":explanations,"research_only":True}
