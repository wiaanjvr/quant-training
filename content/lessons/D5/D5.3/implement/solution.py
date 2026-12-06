def walk_forward_splits(n, train, test, expanding=True):
    if not all(isinstance(v, int) for v in (n, train, test)) or n < 2 or train < 2 or test < 1 or train + test > n:
        raise ValueError("invalid walk-forward dimensions")
    result = []
    for start in range(0, n - train - test + 1, test):
        train_start = 0 if expanding else start
        result.append({"train": [train_start, start + train],
                      "test": [start + train, start + train + test]})
    return result
