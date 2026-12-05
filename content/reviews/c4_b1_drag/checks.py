import numpy as np

from qcheck import check, expect, short

STEADY = [0.008, 0.009, 0.007, 0.008, 0.010, 0.006, 0.008, 0.009, 0.007, 0.008, 0.008, 0.008]
VOLATILE = [0.090, -0.070, 0.110, -0.090, 0.080, -0.060, 0.100, -0.080, 0.070, -0.050, 0.060, -0.064]


def reference(x):
    x = np.array(x)
    a, c = 12 * x.mean(), np.prod(1 + x) ** (12 / len(x)) - 1
    return {"arithmetic": a, "compound": c, "drag": a - c}


def result(s, x, label):
    got = s.call("average_and_compound", x)
    expect.true(isinstance(got, dict) and set(got) == {"arithmetic", "compound", "drag"},
                f'`average_and_compound({label})` should return a dict with "arithmetic", "compound" and "drag", but it returned {short(got)}.')
    return got


@check("The arithmetic averages", concept="port.arithmetic_geometric",
       feedback="The mean monthly return times 12.")
def arithmetic(s):
    for label, x in (("steady", STEADY), ("volatile", VOLATILE)):
        expect.close(result(s, x, label)["arithmetic"], reference(x)["arithmetic"], kind="closed_form", what=f'average_and_compound({label})["arithmetic"]')


@check("The compound returns and the drag", concept="port.arithmetic_geometric",
       feedback="Multiply (1 + r) over the months, raise to 12 / n, subtract one; the drag is the arithmetic minus that.")
def compound(s):
    for label, x in (("steady", STEADY), ("volatile", VOLATILE)):
        got, ref = result(s, x, label), reference(x)
        expect.close(got["compound"], ref["compound"], kind="closed_form", what=f'average_and_compound({label})["compound"]')
        expect.close(got["drag"], ref["drag"], kind="closed_form", what=f'average_and_compound({label})["drag"]')


@check("Any length of record", category="edge", concept="port.arithmetic_geometric",
       feedback="Annualise with 12 / n for any number of months, not a fixed 12.")
def other_length(s):
    x = [0.02, -0.01, 0.015, 0.005, -0.02, 0.01, 0.03, -0.015, 0.0, 0.01, 0.02, -0.005, 0.01, 0.0, 0.02, -0.01, 0.01, 0.005]
    expect.close(result(s, x, "eighteen months")["compound"], reference(x)["compound"], kind="closed_form",
                 what='average_and_compound(eighteen months)["compound"]')
