def review_r_d_ml_loss_metrics(actual, predicted):
    """Recall Loss functions and evaluation metrics with a direct private-wealth example."""
    if not actual or len(actual)!=len(predicted): raise ValueError("vectors")
    a=list(map(float,actual)); p=list(map(float,predicted))
    return sum((x-y)**2 for x,y in zip(a,p))/len(a)
