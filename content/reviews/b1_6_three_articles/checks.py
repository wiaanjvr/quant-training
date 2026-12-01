import numpy as np

from qcheck import CheckFailed, check, expect, short

CAMILLE = np.array([[1.0, 0.9, 0.8], [0.9, 1.0, -0.2], [0.8, -0.2, 1.0]])


def reference(C, floor=1e-6):
    values, V = np.linalg.eigh(C)
    if values[0] >= floor:
        return float(values[0]), C
    B = (V * np.maximum(values, floor)) @ V.T
    d = np.sqrt(np.diag(B))
    return float(values[0]), B / d[:, None] / d[None, :]


def vetted(s, C, what, **kwargs):
    result = s.call("vet_correlations", C, **kwargs)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`{what}` should return a pair `(smallest, C_used)`, but gave {short(result)}.")
    return float(result[0]), np.asarray(result[1], dtype=float)


@check(
    "Camille's table: impossible, and repaired",
    concept="la.nearest_psd",
    feedback="The smallest eigenvalue decides whether the three correlations can hold together. Below the floor, "
    "clip the eigenvalues, rebuild, and divide by the square roots of the new diagonal so that it is all ones.",
)
def camille(s):
    smallest, used = vetted(s, CAMILLE.copy(), "vet_correlations(camille)")
    expected_smallest, expected = reference(CAMILLE)
    expect.close(smallest, expected_smallest, kind="numerical", what="the smallest eigenvalue of Camille's table")
    if used.shape != (3, 3):
        raise CheckFailed(f"The repaired table should be 3 by 3, not {used.shape}.")
    gap = float(np.abs(used - expected).max())
    expect.true(gap <= 1e-9, f"The repaired table differs from the firm's repair by up to {gap:.2g}: it should be "
                f"{np.round(expected, 4).tolist()}. Clip at `floor`, not at zero, and rescale the diagonal.")
    expect.true(np.allclose(np.diag(used), 1.0) and np.linalg.eigvalsh(used)[0] > 0,
                "The repaired table must have ones on its diagonal and no negative eigenvalue.")


@check(
    "A valid table comes back as it went in, and with another floor",
    category="edge",
    concept="la.positive_definite",
    feedback="Repair only when the smallest eigenvalue is below `floor`, and pass `floor` through to the clipping. "
    "A table with every eigenvalue above the floor is used exactly as written.",
)
def valid(s):
    good = np.array([[1.0, 0.68, 0.38], [0.68, 1.0, 0.35], [0.38, 0.35, 1.0]])
    smallest, used = vetted(s, good.copy(), "vet_correlations(a valid table)")
    expect.true(np.array_equal(used, good), "A valid table should come back unchanged.")
    smallest, used = vetted(s, CAMILLE.copy(), "vet_correlations(camille, floor=0.1)", floor=0.1)
    expect.true(np.allclose(used, reference(CAMILLE, 0.1)[1], rtol=1e-9, atol=1e-10),
                "With floor=0.1 the repair should clip at 0.1.")


@check(
    "C is not modified",
    category="quality",
    concept="la.nearest_psd",
    feedback="Camille keeps her table to show what the repair changed. Build new arrays instead of writing into `C`.",
)
def untouched(s):
    s.expect_no_mutation("vet_correlations", CAMILLE.copy())
