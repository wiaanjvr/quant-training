def build_expanding_folds(n_observations, n_folds, initial_train):
    """Build expanding time folds."""
    values = (n_observations, n_folds, initial_train)
    if not all(isinstance(value, int) and not isinstance(value, bool) for value in values):
        raise ValueError("all fold settings must be integers")
    if initial_train < 1 or n_folds < 2 or n_observations < initial_train + n_folds:
        raise ValueError("not enough observations for the requested folds")
    block = (n_observations - initial_train) // n_folds
    if block < 1:
        raise ValueError("every fold needs at least one row")
    return [{"train_end": initial_train + fold * block, "test": [initial_train + fold * block, min(n_observations, initial_train + (fold + 1) * block) - 1]} for fold in range(n_folds)]
