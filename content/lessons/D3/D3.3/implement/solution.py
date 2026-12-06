def evaluate_tree_split(left, right):
    """Calculate a binary tree split's Gini gain."""
    def gini(labels):
        total = len(labels)
        return 1.0 - sum((labels.count(label) / total) ** 2 for label in set(labels))
    if not left or not right:
        raise ValueError("both child nodes must be non-empty")
    parent = list(left) + list(right)
    parent_gini = gini(parent)
    child_gini = len(left) / len(parent) * gini(list(left)) + len(right) / len(parent) * gini(list(right))
    return {"parent_gini": round(parent_gini, 12), "weighted_child_gini": round(child_gini, 12), "gain": round(parent_gini - child_gini, 12)}
