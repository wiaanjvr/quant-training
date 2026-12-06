from math import isfinite

def assess_e6_5(feed):
    """Deduplicate and triage financial news without creating a trading signal."""
    if not isinstance(feed,dict) or not {"articles","holdings","as_of_hour","max_age_hours","source_threshold"} <= feed.keys():
        raise ValueError("feed contract is incomplete")
    seen={}; conflicts=[]; events=[]; duplicates=0
    for article in feed["articles"]:
        if not isinstance(article,dict) or not {"id","hash","entity_id","headline","published_hour","source_reliability","materiality_score","source_id"} <= article.keys():
            raise ValueError("article contract is incomplete")
        h=article["hash"]
        if h in seen:
            prior=seen[h]
            if (prior["entity_id"]!=article["entity_id"] or prior["materiality_score"]!=article["materiality_score"]
                    or prior["headline"]!=article["headline"]):
                conflicts.append(article["id"])
            duplicates += 1; continue
        seen[h]=article
        age=feed["as_of_hour"]-article["published_hour"]
        state="review" if (age > feed["max_age_hours"] or article["source_reliability"] < feed["source_threshold"]
                          or article["entity_id"] not in feed["holdings"]) else "candidate"
        events.append({"id":article["id"],"entity_id":article["entity_id"],"state":state,
                       "age_hours":age,"materiality_score":article["materiality_score"],
                       "source_id":article["source_id"],"not_a_signal":True})
    events.sort(key=lambda x:x["id"])
    review=[x["id"] for x in events if x["state"]=="review"]
    candidate=[x["id"] for x in events if x["state"]=="candidate"]
    return {"events":events,"duplicates":duplicates,"review_ids":review,"candidate_ids":candidate,
            "source_conflicts":sorted(conflicts),
            "triage_summary":{"candidate":len(candidate),"review":len(review),"conflicts":len(set(conflicts))}}
