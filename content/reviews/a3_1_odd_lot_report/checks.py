import numpy as np

from qcheck import CheckFailed, check, expect

BOOK = np.array([400, 12, 1500, 3, 250, 99, 100])


def report(s, quantities, minimum, what):
    """Call the player's function on the array itself, not a copy, so that changes to it are visible."""
    try:
        result = s.fn("report_quantities")(quantities, minimum)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(error).__name__}: {error}") from None
    expect.true(
        isinstance(result, np.ndarray),
        f"`{what}` should return a NumPy array, but it returned a {type(result).__name__}.",
    )
    expect.true(result.shape == quantities.shape, f"`{what}` has shape {result.shape}; it should be {quantities.shape}.")
    return result


@check(
    "Odd lots below the minimum are 0 in the report, everything else is unchanged",
    concept="ds.numpy_indexing",
    feedback="`quantities < minimum` is a mask of the odd lots, and assigning 0 through it sets exactly "
    "those. A count equal to the minimum is not an odd lot.",
)
def hidden_lots(s):
    result = report(s, BOOK.copy(), 100, "report_quantities(quantities, 100)")
    expect.equal(result.tolist(), [400, 0, 1500, 0, 250, 0, 100], what="report_quantities(quantities, 100).tolist()")


@check(
    "The book keeps its odd lots",
    category="quality",
    concept="ds.numpy_indexing",
    feedback="Assigning through a mask writes into the array the mask is applied to. `result = quantities` "
    "is a second name for the same array, not a copy, and a slice such as `quantities[:]` is a view. Call "
    "`.copy()` and change only the copy.",
)
def book_untouched(s):
    book = BOOK.copy()
    report(s, book, 100, "report_quantities(quantities, 100)")
    expect.equal(book.tolist(), BOOK.tolist(), what="quantities after report_quantities(quantities, 100)")


@check(
    "Share counts stay whole numbers",
    category="edge",
    concept="ds.numpy_arrays",
    feedback="An array's dtype follows what you build it from. Assign the integer `0`, not `0.0` or "
    "`np.nan`, and the copy of an integer array stays integer; NaN cannot be stored in an integer array at "
    "all, and a float array of share counts prints 1500 as 1500.0.",
)
def integer_counts(s):
    result = report(s, BOOK.copy(), 100, "report_quantities(quantities, 100)")
    expect.true(
        result.dtype.kind in "iu",
        f"`report_quantities(quantities, 100)` has dtype {result.dtype}; share counts should stay integers.",
    )


@check(
    "A matrix of accounts by tickers works the same way",
    category="edge",
    concept="ds.numpy_arrays",
)
def matrix(s):
    book = np.array([[400, 12, 0], [3, 1500, 250]])
    result = report(s, book.copy(), 50, "report_quantities(book, 50)")
    expect.equal(result.tolist(), [[400, 0, 0], [0, 1500, 250]], what="report_quantities(book, 50).tolist()")
    result = report(s, book.copy(), 0, "report_quantities(book, 0)")
    expect.equal(result.tolist(), book.tolist(), what="report_quantities(book, 0).tolist()")
