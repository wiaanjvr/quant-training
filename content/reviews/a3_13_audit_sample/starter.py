import numpy as np
import pandas as pd


def review_sample(account_ids, n, seed):
    """n distinct accounts chosen at random, reproducibly from the seed, sorted A to Z."""
    ...


accounts = pd.read_csv("accounts.csv")
print(len(accounts), "accounts")
