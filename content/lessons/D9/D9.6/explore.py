def triage_alerts(scores, categories, minimum_score=1.5, capacity=10):
    """Triage alerts with explicit validation."""
    if len(scores)!=len(categories) or not scores: raise ValueError("scores and categories must be non-empty and equal")
    if capacity < 1: raise ValueError("capacity must be positive")
    ranked=sorted(zip(range(len(scores)),[float(s) for s in scores],categories),key=lambda x:x[1],reverse=True)
    alerts=[{"row":i,"score":s,"category":c} for i,s,c in ranked if s>=minimum_score][:int(capacity)]
    return {"alerts":alerts,"alert_count":len(alerts),"suppressed":len(scores)-len(alerts),"top_score":ranked[0][1]}

example_args = ([0.5, 2.1, 3.2], ['routine', 'cash', 'identity'], 1.5, 2)

print("Demo loaded. The function runs, but no experiment variables have been created.")
