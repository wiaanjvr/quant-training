def out_of_bag_average(tree_predictions, row_index):
    """Compute an OOB prediction for one company-quarter."""
    if not tree_predictions or not isinstance(row_index, int) or row_index < 0:
        raise ValueError("tree predictions and row index are invalid")
    out = []
    sampled = 0
    for prediction, trained in tree_predictions:
        indices = set(int(value) for value in trained)
        if row_index in indices:
            sampled += 1
        else:
            out.append(float(prediction))
    if not out:
        raise ValueError("at least one tree must be out of bag")
    return {"oob_prediction": sum(out) / len(out), "trees_used": len(out), "trees_in_sample": sampled}
