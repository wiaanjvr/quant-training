import math

from qcheck import CheckFailed, check, expect, short


def result_of(s, cells):
    out = s.call("to_millions", cells)
    if not isinstance(out, list) or len(out) != len(cells):
        raise CheckFailed(f"`to_millions(...)` should return a list with one value per cell; it returned {short(out)}.")
    return out


@check("Separators, brackets and units", concept="ds.data_cleaning",
       feedback="Drop the separators, make a bracketed figure negative, and divide thousands by 1,000 to get millions.")
def figures(s):
    expect.seq_close(result_of(s, ["12,500", "(1,340)", " 7,005 ", "250"]), [12.5, -1.34, 7.005, 0.25], tol=1e-12,
                     what="to_millions(['12,500', '(1,340)', ' 7,005 ', '250'])")


@check("A dash is zero", concept="ds.data_cleaning",
       feedback="In a financial table a dash is a reported zero.")
def dash(s):
    expect.seq_close(result_of(s, ["-", " - "]), [0.0, 0.0], tol=0.0, what="to_millions(['-', ' - '])")


@check("Empty and unreadable cells are NaN, not zero", category="edge", concept="ds.data_cleaning",
       feedback="A cell with no figure in it was not reported. Return float('nan') so that it cannot be added up as zero.")
def missing(s):
    out = result_of(s, ["", "n/a", "(2,000)"])
    expect.true(math.isnan(out[0]) and math.isnan(out[1]), f"`to_millions(['', 'n/a', '(2,000)'])` should start with two NaNs; it is {out}.")
    expect.close(out[2], -2.0, tol=1e-12, what="to_millions(['', 'n/a', '(2,000)'])[2]")
