def assess_e6_8(report):
    """Assemble client-scoped historical commentary with compliance gates."""
    if not isinstance(report,dict) or not {"client_id","period","currency","computed_facts","phrase_candidates","permitted_client_ids","required_disclosure","human_compliance_owner"} <= report.keys():
        raise ValueError("report contract is incomplete")
    included=[]; privacy=[]; phrases=[]; blocked=[]
    for fact in report["computed_facts"]:
        if not {"client_id","metric","value","period","currency"} <= fact.keys(): raise ValueError("fact contract is incomplete")
        if (fact["client_id"] != report["client_id"] or fact["client_id"] not in report["permitted_client_ids"]
                or fact["period"] != report["period"] or fact["currency"] != report["currency"]):
            privacy.append(fact["metric"])
            continue
        included.append(fact); phrases.append(f'{fact["metric"]}: {fact["value"]} {fact["currency"]}')
    banned=("guarantee","will outperform","best for you","risk free")
    for candidate in report["phrase_candidates"]:
        if not isinstance(candidate,dict) or not {"text","balanced"} <= candidate.keys():
            raise ValueError("phrase contract is incomplete")
        text=candidate["text"]
        if any(marker in text.lower() for marker in banned) or candidate["balanced"] is not True:
            blocked.append(text)
        else:
            phrases.append(text)
    disclosure=report["required_disclosure"]
    return {"commentary":" | ".join(phrases),"included_metrics":[f["metric"] for f in included],
            "blocked_phrases":blocked,"privacy_failures":sorted(privacy),"disclosure":disclosure,
            "compliance_required":bool(blocked or privacy or not report["human_compliance_owner"]),
            "research_support_only":True}
