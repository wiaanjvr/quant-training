import math

def monitoring_plan_score(reference, current, recent_metric, reference_metric, threshold=0.1):
    """Monitoring plan score with explicit validation."""
    if len(reference)!=len(current) or not reference: raise ValueError("reference and current distributions must be equal and non-empty")
    if any(a<0 for a in reference+current) or not math.isclose(sum(reference),1,abs_tol=1e-8) or not math.isclose(sum(current),1,abs_tol=1e-8): raise ValueError("distributions must be non-negative and sum to one")
    psi=0.0
    for p,q in zip(reference,current):
        p=max(float(p),1e-12); q=max(float(q),1e-12); psi+=(q-p)*math.log(q/p)
    decay=float(reference_metric)-float(recent_metric)
    action='stop' if decay>=2*threshold else ('investigate' if psi>=threshold or decay>=threshold else 'continue')
    return {"psi":psi,"metric_decay":decay,"action":action,"requires_labels":decay>=threshold}
