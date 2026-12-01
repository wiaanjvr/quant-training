import copy

from qcheck import CheckFailed, check, expect

DEPTH = (
    "`dict(standard)` and `standard.copy()` make a new outer dict that still refers to the same inner list "
    "and the same inner dict. `copy.deepcopy(standard)` copies those as well."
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


def standard_mandate():
    return {
        "name": "Standard",
        "excluded_sectors": ["Gambling"],
        "limits": {"max_position": 0.10, "min_cash": 0.02},
    }


def as_mandate(result, what):
    expect.is_type(result, dict, what=what)
    expect.true(
        isinstance(result.get("excluded_sectors"), list) and isinstance(result.get("limits"), dict),
        f"`{what}` should be a mandate with an \"excluded_sectors\" list and a \"limits\" dict, but it is {result!r}.",
    )
    return result


@check("client_mandate: the client's name, the standard exclusions and then the new ones", concept="py.references")
def builds_the_mandate(s):
    what = 'client_mandate(standard, "Adeyemi", ["Tobacco", "Gambling", "Weapons"])'
    result = as_mandate(run(s, what, "client_mandate", standard_mandate(), "Adeyemi", ["Tobacco", "Gambling", "Weapons"]), what)
    expect.equal(
        result,
        {
            "name": "Adeyemi",
            "excluded_sectors": ["Gambling", "Tobacco", "Weapons"],
            "limits": {"max_position": 0.10, "min_cash": 0.02},
        },
        what=what,
    )
    plain = as_mandate(run(s, 'client_mandate(standard, "Okafor", [])', "client_mandate", standard_mandate(), "Okafor", []), "client_mandate(...)")
    expect.equal(plain["excluded_sectors"], ["Gambling"], what='client_mandate(standard, "Okafor", [])["excluded_sectors"]')


@check(
    "The standard mandate comes out of the call exactly as it went in",
    concept="py.references",
    feedback=DEPTH + " Appending to the copy's list is then safe; appending to the standard's list is the bug.",
)
def standard_untouched(s):
    standard = standard_mandate()
    run(s, 'client_mandate(standard, "Adeyemi", ["Tobacco"])', "client_mandate", standard, "Adeyemi", ["Tobacco"])
    expect.true(
        standard == standard_mandate(),
        f"After `client_mandate(standard, \"Adeyemi\", [\"Tobacco\"])` the standard mandate is {standard!r}.",
    )


@check(
    "Later edits to a client's mandate, at any depth, do not reach the standard",
    category="edge",
    concept="py.references",
    feedback=DEPTH,
)
def later_edits_stay_put(s):
    standard = standard_mandate()
    what = 'client_mandate(standard, "Hartwell", [])'
    result = as_mandate(run(s, what, "client_mandate", standard, "Hartwell", []), what)
    result["excluded_sectors"].append("Alcohol")
    expect.true(
        standard["excluded_sectors"] == ["Gambling"],
        "Appending a sector to the client's mandate also added it to the standard mandate: the two share one list.",
    )
    result["limits"]["max_position"] = 0.05
    expect.true(
        standard["limits"]["max_position"] == 0.10,
        "Tightening a limit in the client's mandate also changed the standard mandate: the two share one "
        "\"limits\" dict.",
    )


@check(
    "shares_state: True for one object under two names, False for equal contents",
    concept="py.references",
    feedback="Two mandates built separately are equal and share nothing. `is` asks whether two names refer "
    "to the same object; `==` cannot tell.",
)
def identity_not_equality(s):
    standard = standard_mandate()
    shallow = dict(standard)
    shallow["name"] = "Lindqvist"
    half = {"name": "Mbeki", "excluded_sectors": list(standard["excluded_sectors"]), "limits": standard["limits"]}
    expect.equal(run(s, "shares_state(standard, shallow_copy)", "shares_state", standard, shallow), True, what="shares_state(standard, dict(standard))")
    expect.equal(run(s, "shares_state(standard, half_copy)", "shares_state", standard, half), True, what="shares_state(standard, mandate_sharing_only_limits)")
    expect.equal(run(s, "shares_state(standard, standard)", "shares_state", standard, standard), True, what="shares_state(standard, standard)")
    expect.equal(run(s, "shares_state(standard, deep_copy)", "shares_state", standard, copy.deepcopy(standard)), False, what="shares_state(standard, copy.deepcopy(standard))")
    expect.equal(run(s, "shares_state(standard, rebuilt)", "shares_state", standard, standard_mandate()), False, what="shares_state(standard, equal_mandate_built_separately)")


@check(
    "Two clients created from the same standard share nothing with it or with each other",
    category="quality",
    concept="py.references",
    feedback="Every client's mandate must own its list and its limits. Check with your own `shares_state`.",
)
def clients_are_separate(s):
    standard = standard_mandate()
    first = as_mandate(run(s, "client_mandate(...)", "client_mandate", standard, "Adeyemi", ["Tobacco"]), "client_mandate(...)")
    second = as_mandate(run(s, "client_mandate(...)", "client_mandate", standard, "Okafor", []), "client_mandate(...)")
    for one, other, names in [(first, standard, "the Adeyemi mandate and the standard"), (second, standard, "the Okafor mandate and the standard"), (first, second, "the Adeyemi and Okafor mandates")]:
        expect.true(
            one["excluded_sectors"] is not other["excluded_sectors"] and one["limits"] is not other["limits"],
            f"After two calls to `client_mandate`, {names} share a list or a dict.",
        )
    expect.equal(second["excluded_sectors"], ["Gambling"], what="the Okafor mandate's excluded sectors")
    expect.equal(run(s, "shares_state(first, second)", "shares_state", first, second), False, what="shares_state(adeyemi_mandate, okafor_mandate)")
