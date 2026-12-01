def shrunk_rates(kept, clients, prior_successes, prior_failures):
    """Posterior mean retention rate of each adviser under a Beta prior."""
    return [(prior_successes + k) / (prior_successes + prior_failures + n) for k, n in zip(kept, clients)]


print(shrunk_rates([10, 46, 171, 57], [10, 50, 190, 64], 36, 4))
