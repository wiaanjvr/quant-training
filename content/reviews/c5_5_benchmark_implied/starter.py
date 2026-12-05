def benchmark_implied(weights, vols, corr, premium):
    """(delta, implied excess returns) that make the benchmark the mean-variance optimum."""
    pass


print(benchmark_implied([0.7, 0.3], [0.16, 0.06], [[1.0, 0.1], [0.1, 1.0]], 0.04))
