def review_panel_boundary(dates, train_end):
    """Concept recall: ml.cross_sectional_ml."""
    if not dates: raise ValueError("dates are required")
    train=sum(d<=train_end for d in dates); return {"train":train,"test":len(dates)-train,"leakage":any(d<=train_end and i>len(dates)//2 for i,d in enumerate(dates))}
