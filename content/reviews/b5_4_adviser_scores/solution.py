def pooled_scores(means, standard_errors, firm_mean, spread):
    """Each adviser's average pulled towards the firm's mean, by the precision of each."""
    pooled = []
    for mean, se in zip(means, standard_errors):
        weight = se**2 / (se**2 + spread**2)
        pooled.append(weight * firm_mean + (1 - weight) * mean)
    return pooled


print(pooled_scores([9.1, 7.9, 6.8, 7.5], [0.9, 0.2, 0.6, 0.15], 7.6, 0.4))
