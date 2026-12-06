def review_r_d_ml_oob_error(tree_predictions, trained_rows, row_index):
    """Recall Out-of-bag error with a direct private-wealth example."""
    if not tree_predictions or row_index<0 or row_index>=len(trained_rows): raise ValueError("oob")
    x=[float(p) for p,t in zip(tree_predictions,trained_rows) if int(row_index) not in t]
    if not x: raise ValueError("no OOB trees")
    return sum(x)/len(x)
