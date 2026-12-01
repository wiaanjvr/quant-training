import copy

from qcheck import CheckFailed, check, expect

IDENTITY = (
    "`==` compares contents; `is` (or comparing `id()` values) asks whether two names refer to one object. "
    "Sharing is a question of identity."
)
DEPTH = (
    "`dict(x)`, `x.copy()` and `list(x)` copy one level: the new container still refers to the same inner "
    "lists and dicts. `copy.deepcopy(x)` copies everything inside as well."
)


def run(s, what, name, *args):
    """Call the player's function on these exact objects (no defensive copy), so identity can be examined."""
    function = s.fn(name)
    try:
        return function(*args)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def balanced():
    return {
        "model": "Balanced",
        "holdings": [
            {"ticker": "HLX", "weight": 0.40},
            {"ticker": "ORB", "weight": 0.35},
            {"ticker": "VHG", "weight": 0.25},
        ],
    }


def tangled_book():
    """Okafor and Hartwell are one dict, Lindqvist is a shallow copy of it, Adeyemi was built separately."""
    model = balanced()
    return {"Okafor": model, "Hartwell": model, "Lindqvist": dict(model), "Adeyemi": balanced()}


def parts(portfolio):
    """Every mutable object that makes up a portfolio: the dict, its holdings list and each holding."""
    return [portfolio, portfolio["holdings"], *portfolio["holdings"]]


def shared_between(first, second):
    return any(mine is theirs for mine in parts(first) for theirs in parts(second))


def as_book(result, what):
    expect.is_type(result, dict, what=what)
    for client, portfolio in result.items():
        expect.true(
            isinstance(portfolio, dict) and isinstance(portfolio.get("holdings"), list),
            f"`{what}` should map each client to a portfolio dict with a \"holdings\" list, "
            f"but `{client}` maps to {portfolio!r}.",
        )
    return result


@check("aliased_clients: three clients sharing one list are found", concept="py.references", feedback=IDENTITY)
def shared_list_found(s):
    result = run(s, "aliased_clients(book)", "aliased_clients", tangled_book())
    expect.equal(result, ["Hartwell", "Lindqvist", "Okafor"], what="aliased_clients(book)")


@check(
    "aliased_clients: equal lists that are separate objects are not reported",
    category="edge",
    concept="py.references",
    feedback=IDENTITY + " Four portfolios built separately from the same model are equal, and not tangled.",
)
def equal_is_not_shared(s):
    book = {"Okafor": balanced(), "Hartwell": balanced(), "Lindqvist": balanced(), "Adeyemi": balanced()}
    result = run(s, "aliased_clients(book)", "aliased_clients", book)
    expect.equal(result, [], what="aliased_clients(book_of_separate_but_equal_portfolios)")


@check("aliased_clients: two separate tangles are both reported; an empty book has none", category="edge", concept="py.dicts")
def two_groups_and_empty(s):
    growth, income = balanced(), balanced()
    book = {
        "Okafor": growth,
        "Mbeki": {"model": "Income", "holdings": income["holdings"]},
        "Adeyemi": balanced(),
        "Hartwell": dict(growth),
        "Castellan": income,
    }
    result = run(s, "aliased_clients(book)", "aliased_clients", book)
    expect.equal(result, ["Castellan", "Hartwell", "Mbeki", "Okafor"], what="aliased_clients(book_with_two_tangles)")
    expect.equal(run(s, "aliased_clients({})", "aliased_clients", {}), [], what="aliased_clients({})")


@check("assign_model: the model's contents plus the client's name", concept="py.references")
def assign_contents(s):
    model = balanced()
    result = run(s, 'assign_model(model, "Okafor")', "assign_model", model, "Okafor")
    expect.is_type(result, dict, what='assign_model(model, "Okafor")')
    expected = balanced()
    expected["client"] = "Okafor"
    expect.equal(result, expected, what='assign_model(model, "Okafor")')


@check(
    "assign_model: later edits to the result, at any depth, do not reach the model",
    concept="py.references",
    feedback=DEPTH,
)
def assign_independent(s):
    model = balanced()
    result = run(s, 'assign_model(model, "Okafor")', "assign_model", model, "Okafor")
    expect.is_type(result, dict, what='assign_model(model, "Okafor")')
    expect.true(result is not model, "`assign_model` returned the model itself instead of a new portfolio.")
    expect.true(
        isinstance(result.get("holdings"), list) and len(result["holdings"]) == 3,
        '`assign_model(model, "Okafor")["holdings"]` should be a list of the model\'s three holdings.',
    )
    result["holdings"].append({"ticker": "KDR", "weight": 0.05})
    expect.true(
        len(model["holdings"]) == 3,
        "Appending a holding to the assigned portfolio also appended it to the model: the two share one "
        "holdings list.",
    )
    result["holdings"][0]["weight"] = 0.10
    expect.true(
        model["holdings"][0]["weight"] == 0.40,
        "Changing a weight inside the assigned portfolio changed the same weight in the model: the list "
        "was copied, but the holdings inside it are still shared.",
    )


@check(
    "assign_model leaves the model as it found it, and two assignments are independent of each other",
    category="quality",
    concept="py.references",
    feedback="Add the \"client\" key to the copy, not to the model. Every client must get their own copy.",
)
def assign_leaves_model(s):
    s.expect_no_mutation("assign_model", balanced(), "Okafor")
    model = balanced()
    first = run(s, 'assign_model(model, "Okafor")', "assign_model", model, "Okafor")
    second = run(s, 'assign_model(model, "Hartwell")', "assign_model", model, "Hartwell")
    expect.is_type(first, dict, what='assign_model(model, "Okafor")')
    expect.is_type(second, dict, what='assign_model(model, "Hartwell")')
    expect.equal(first.get("client"), "Okafor", what='assign_model(model, "Okafor")["client"]')
    expect.equal(second.get("client"), "Hartwell", what='assign_model(model, "Hartwell")["client"]')
    expect.true(
        not shared_between(first, second),
        "Two portfolios assigned from the same model share an object with each other.",
    )


@check("untangle: the new book has the same clients and contents, and the old book is untouched", concept="py.references")
def untangle_same_contents(s):
    book = tangled_book()
    before = copy.deepcopy(book)
    result = as_book(run(s, "untangle(book)", "untangle", book), "untangle(book)")
    expect.equal(result, before, what="untangle(book)")
    expect.equal(list(result), list(before), what="list(untangle(book))")
    expect.true(result is not book, "`untangle` returned the book it was given instead of a new one.")
    expect.true(
        book == before and book["Okafor"] is book["Hartwell"],
        "`untangle` changed the book it was given. Build a new book and leave the old one exactly as it was.",
    )


@check(
    "untangle: afterwards no two clients share a portfolio, a holdings list or a holding",
    concept="py.references",
    feedback="`copy.deepcopy(book)` copies the book faithfully, sharing included: clients who shared a list "
    "in the original share one new list in the copy. Copy each client's portfolio in a separate call.",
)
def untangle_separates(s):
    book = tangled_book()
    result = as_book(run(s, "untangle(book)", "untangle", book), "untangle(book)")
    clients = list(result)
    for index, first in enumerate(clients):
        for second in clients[index + 1 :]:
            expect.true(
                not shared_between(result[first], result[second]),
                f"In `untangle(book)`, {first} and {second} still share an object: a change to one would "
                "appear in the other.",
            )
    for client in clients:
        expect.true(
            client in book and not shared_between(result[client], book[client]),
            f"In `untangle(book)`, {client}'s portfolio still shares an object with the original book.",
        )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.references",
    feedback="A hidden case hides the sharing one level further down: every client has their own holdings "
    "list, but the lists contain the same holding dicts, and the model carries a second nested structure "
    "beside its holdings. Independence has to hold at every depth, not only at the level you can see.",
)
def deeper_sharing(s):
    holdings = balanced()["holdings"]
    book = {
        "Okafor": {"model": "Balanced", "holdings": list(holdings)},
        "Hartwell": {"model": "Balanced", "holdings": list(holdings)},
    }
    result = as_book(run(s, "untangle(book)", "untangle", book), "untangle(book)")
    result["Okafor"]["holdings"][0]["weight"] = 0.05
    expect.true(result["Hartwell"]["holdings"][0]["weight"] == 0.40, "a holding is still shared between two clients")
    expect.true(holdings[0]["weight"] == 0.40, "a holding is still shared with the original book")

    model = balanced()
    model["limits"] = {"max_weight": 0.45, "excluded": ["TMS"]}
    assigned = run(s, "assign_model(model, client)", "assign_model", model, "Adeyemi")
    expect.is_type(assigned, dict, what="assign_model(model, client)")
    assigned["limits"]["excluded"].append("KDR")
    assigned["limits"]["max_weight"] = 0.30
    expect.true(model["limits"] == {"max_weight": 0.45, "excluded": ["TMS"]}, "a nested structure is still shared")
