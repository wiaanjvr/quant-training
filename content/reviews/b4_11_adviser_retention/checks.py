from scipy import stats

from qcheck import check, expect, short

KEPT, CLIENTS = [10, 46, 171, 57], [10, 50, 190, 64]


def reference(kept, clients, c, d):
    return [stats.beta(c + k, d + n - k).mean() for k, n in zip(kept, clients)]


def rates(s, args, label):
    got = s.call("shrunk_rates", *args)
    expect.true(isinstance(got, (list, tuple)) and len(got) == len(args[0]), f"`shrunk_rates({label})` should return one rate per adviser, but it returned {short(got)}.")
    return list(got)


@check("The four advisers under the firm's prior", concept="stat.conjugate_updating",
       feedback="Add each adviser's kept clients to the prior's first parameter and lost clients to its second; the "
       "posterior mean is the first parameter over their sum.")
def four(s):
    got = rates(s, (KEPT, CLIENTS, 36, 4), "kept, clients, 36, 4")
    for i, want in enumerate(reference(KEPT, CLIENTS, 36, 4)):
        expect.close(got[i], want, kind="closed_form", what=f"shrunk_rates(...)[{i}]")


@check("Small books move furthest", concept="stat.shrinkage",
       feedback="The perfect record of ten clients should end up much further below its raw 100% than the larger books "
       "end up from their raw rates.")
def small_books(s):
    got = rates(s, (KEPT, CLIENTS, 36, 4), "kept, clients, 36, 4")
    moves = [abs(r - k / n) for r, k, n in zip(got, KEPT, CLIENTS)]
    expect.true(moves[0] == max(moves), "The adviser with ten clients should move furthest from their raw rate.")


@check("Another prior", category="edge", concept="stat.conjugate_updating",
       feedback="Use the prior parameters you are given: a flat Beta(1, 1) prior adds one imaginary keep and one loss.")
def flat(s):
    got = rates(s, (KEPT, CLIENTS, 1, 1), "kept, clients, 1, 1")
    for i, want in enumerate(reference(KEPT, CLIENTS, 1, 1)):
        expect.close(got[i], want, kind="closed_form", what=f"shrunk_rates(kept, clients, 1, 1)[{i}]")
