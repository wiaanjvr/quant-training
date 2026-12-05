from qcheck import check, expect, short


def reference(means, ses, mu, tau):
    """Precisions add: (mu / tau^2 + m / se^2) / (1 / tau^2 + 1 / se^2)."""
    return [(mu / tau**2 + m / se**2) / (1 / tau**2 + 1 / se**2) for m, se in zip(means, ses)]


def pooled(s, args, label):
    got = s.call("pooled_scores", *args)
    expect.true(isinstance(got, (list, tuple)) and len(got) == len(args[0]), f"`pooled_scores({label})` should return one score per adviser, but returned {short(got)}.")
    return [float(v) for v in got]


@check("Camille's four advisers", concept="stat.hierarchical_models",
       feedback="Weight the firm's mean by se^2 / (se^2 + spread^2) and the adviser's own average by the rest.")
def four(s):
    args = ([9.1, 7.9, 6.8, 7.5], [0.9, 0.2, 0.6, 0.15], 7.6, 0.4)
    expect.seq_close(pooled(s, args, "the four advisers"), reference(*args), tol=1e-9, what="pooled_scores(the four advisers)")


@check("Noisier averages move further", concept="stat.hierarchical_models",
       feedback="The adviser with three responses (standard error 0.9) should move furthest towards the firm's mean.")
def noisy(s):
    got = pooled(s, ([9.1, 7.9, 6.8, 7.5], [0.9, 0.2, 0.6, 0.15], 7.6, 0.4), "the four advisers")
    moves = [abs(g - m) for g, m in zip(got, [9.1, 7.9, 6.8, 7.5])]
    expect.true(moves[0] == max(moves), "The adviser with the noisiest average should move furthest.")


@check("A wider population", category="edge", concept="stat.hierarchical_models",
       feedback="Use the spread you are given: when advisers differ a lot, each average keeps more of its own weight.")
def wider(s):
    args = ([9.1, 7.9], [0.9, 0.2], 7.6, 2.0)
    expect.seq_close(pooled(s, args, "a wide population"), reference(*args), tol=1e-9, what="pooled_scores(a wide population)")
