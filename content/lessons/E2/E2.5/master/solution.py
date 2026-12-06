def paired_eval(candidate, baseline):
    if not isinstance(candidate,list) or not isinstance(baseline,list) or not candidate or len(candidate)!=len(baseline):
        raise ValueError("paired non-empty lists required")
    if any(not isinstance(x,int) or isinstance(x,bool) or x not in (0,1) for x in candidate+baseline):
        raise ValueError("scores must be 0 or 1")
    diff=[a-b for a,b in zip(candidate,baseline)]
    return {"candidate_rate":sum(candidate)/len(candidate),"baseline_rate":sum(baseline)/len(baseline),
            "difference":sum(diff)/len(diff),"sample_size":len(diff),"paired_regressions":[i for i,x in enumerate(diff) if x<0]}

def evaluate_task_set(cases, case_slices):
    if not isinstance(cases,list) or not cases or not isinstance(case_slices,list) or not case_slices:
        raise ValueError("cases and case slices required")
    candidate=[row.get("candidate") for row in cases]; baseline=[row.get("baseline") for row in cases]
    result=paired_eval(candidate,baseline)
    slice_scores={}
    for name in case_slices:
        selected=[row for row in cases if row.get("slice")==name]
        slice_scores[name]=sum(row["candidate"] for row in selected)/len(selected) if selected else None
    return {**result,"slice_scores":slice_scores}

def evaluation_decision(cases, case_slices, minimum_lift, maximum_regressions):
    if not isinstance(minimum_lift,(int,float)) or isinstance(minimum_lift,bool) or not isinstance(maximum_regressions,int) or isinstance(maximum_regressions,bool) or maximum_regressions<0:
        raise ValueError("decision limits required")
    report=evaluate_task_set(cases,case_slices)
    report.update({"passes":report["difference"]>=minimum_lift and len(report["paired_regressions"])<=maximum_regressions,
                   "limitations":"this held-out sample does not establish future production performance",
                   "model_grader":"not used for exact fields"})
    return report
