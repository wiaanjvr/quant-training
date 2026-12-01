import numpy as np
import pandas as pd


def review_sample(account_ids, n, seed):
    """n distinct accounts chosen at random, reproducibly from the seed, sorted A to Z."""
    pool = sorted(set(account_ids))  # one canonical order, whatever order the list arrived in
    if n > len(pool):
        raise ValueError(f"cannot sample {n} accounts from {len(pool)}")
    draw = np.random.default_rng(seed).choice(pool, size=n, replace=False)
    return sorted(str(account) for account in draw)


accounts = pd.read_csv("accounts.csv")
print(review_sample(list(accounts["account_id"]), 6, seed=20261231))
