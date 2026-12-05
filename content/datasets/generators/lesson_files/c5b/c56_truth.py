"""C5.6: expectations of the resampled weights (c5_definitions.md section 8), for the sampled checks of the Master and
the lesson's prose. For each quarter end: 20,000 iid bootstrap resamples of the 252-day window, the naive optimiser
(delta 4, long-only, 10% cap) solved exactly on each. Saves every per-resample solution to the scratch file named in
OUT (large; not part of the repository) and prints the means and spreads that checks.py hard-codes. Also simulates the
spread of a player's mean quarterly turnover at B = 200 by subsampling the stored solutions."""
import sys
from multiprocessing import Pool

import numpy as np

from c5b_common import quarter_ends, usd_returns, utility_qp

B = 20000
OUT = sys.argv[1] if len(sys.argv) > 1 else "c56_resamples.npz"


def solve_block(args):
    q_index, seed, count = args
    r = usd_returns()
    q = quarter_ends(r.index)[q_index]
    X = r.loc[:q].iloc[-252:].to_numpy()
    rng = np.random.default_rng(seed)
    out = np.empty((count, X.shape[1]))
    for b in range(count):
        x = X[rng.integers(0, len(X), len(X))]
        out[b] = utility_qp(x.mean(0) * 252, np.cov(x, rowvar=False) * 252)
    return q_index, out


if __name__ == "__main__":
    r = usd_returns()
    qe = quarter_ends(r.index)
    jobs = [(i, 20261201 + 1000 * i + k, B // 10) for i in range(len(qe)) for k in range(10)]
    with Pool(10) as pool:
        parts = pool.map(solve_block, jobs)
    sols = {i: np.vstack([o for j, o in parts if j == i]) for i in range(len(qe))}
    np.savez_compressed(OUT, **{str(i): sols[i] for i in sols})
    T = list(r.columns)
    for i, q in enumerate(qe):
        W = sols[i]
        print(q.date(), "mean", np.round(W.mean(0), 6).tolist())
        print(q.date(), "sd  ", np.round(W.std(0, ddof=1), 6).tolist())
    means = np.array([sols[i].mean(0) for i in range(len(qe))])
    to = np.abs(np.diff(means, axis=0)).sum(axis=1)
    print("resampled (B=20000) mean turnover", to.mean(), to.round(3), "holdings", (means > 1e-4).sum(axis=1))
    rng = np.random.default_rng(7)
    sims = []
    for _ in range(2000):
        m = np.array([sols[i][rng.integers(0, B, 200)].mean(0) for i in range(len(qe))])
        sims.append(np.abs(np.diff(m, axis=0)).sum(axis=1).mean())
    print("player's mean quarterly turnover at B=200: mean", np.mean(sims), "sd", np.std(sims, ddof=1))
