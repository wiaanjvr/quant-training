from qcheck import CheckFailed, check, expect


def profile_class(s):
    if "RiskProfile" not in s.ns or not isinstance(s.ns["RiskProfile"], type):
        raise CheckFailed("I could not find a class called `RiskProfile` at the top level of your file.")
    return s.ns["RiskProfile"]


def profile(s, name):
    """Create a RiskProfile, turning any failure into a readable message."""
    klass = profile_class(s)
    try:
        return klass(name)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f'`RiskProfile("{name}")` raised {type(exc).__name__}: {exc}', raised=type(exc).__name__
        ) from None


def name_of(item, what):
    """The name a profile carries."""
    if not hasattr(item, "name"):
        raise CheckFailed(f"`{what}.name` does not exist. Store the name in `__init__` with `self.name = name`.")
    return item.name


def compare(operation, what):
    """Evaluate a comparison between two profiles, which must give True or False."""
    try:
        result = operation()
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(result, bool):
        raise CheckFailed(f"`{what}` should be True or False, but it gave {result!r}.")
    return result


def names(profiles):
    return [name_of(item, "profile") for item in profiles]


@check("A profile keeps its name, and repr reads like the call that built it", concept="py.classes")
def keeps_name(s):
    balanced = profile(s, "Balanced")
    expect.equal(name_of(balanced, 'RiskProfile("Balanced")'), "Balanced", what='RiskProfile("Balanced").name')
    try:
        text = repr(balanced)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f'`repr(RiskProfile("Balanced"))` raised {type(exc).__name__}: {exc}') from None
    expect.equal(text, "RiskProfile('Balanced')", what='repr(RiskProfile("Balanced"))')


@check(
    "A name that is not on the scale is refused",
    category="edge",
    concept="py.classes",
    feedback="The scale is a class attribute, shared by every profile: `self.SCALE`. Test membership in "
    "`__init__` and raise `ValueError` before the name is stored.",
)
def refuses_unknown(s):
    klass = profile_class(s)
    for name in ("Medium", "Speculative", ""):
        try:
            klass(name)
        except ValueError:
            continue
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(
                f'`RiskProfile("{name}")` should raise ValueError, but it raised {type(exc).__name__}: {exc}'
            ) from None
        raise CheckFailed(f'`RiskProfile("{name}")` should raise ValueError, but the profile was created.')
    for name in ("Cautious", "Balanced", "Growth", "Adventurous"):
        profile(s, name)


@check(
    "Two profiles with the same name are equal",
    concept="py.dunder_methods",
    feedback="Without `__eq__`, `==` asks whether two names refer to the same object. Two clients' "
    "profiles are separate objects, so `__eq__` has to compare the names.",
)
def equality(s):
    expect.true(
        compare(lambda: profile(s, "Growth") == profile(s, "Growth"), 'RiskProfile("Growth") == RiskProfile("Growth")'),
        '`RiskProfile("Growth") == RiskProfile("Growth")` should be True.',
    )
    expect.true(
        not compare(lambda: profile(s, "Growth") == profile(s, "Balanced"), 'RiskProfile("Growth") == RiskProfile("Balanced")'),
        '`RiskProfile("Growth") == RiskProfile("Balanced")` should be False.',
    )


@check(
    "< follows the scale, not the alphabet",
    concept="py.dunder_methods",
    feedback="Comparing the names compares spelling: 'Adventurous' sorts before 'Cautious'. Compare each "
    "name's position on the scale instead: `self.SCALE.index(self.name)`.",
)
def follows_scale(s):
    cautious, balanced, growth, adventurous = (profile(s, n) for n in ("Cautious", "Balanced", "Growth", "Adventurous"))
    expect.true(compare(lambda: cautious < balanced, "cautious < balanced"), "`cautious < balanced` should be True.")
    expect.true(compare(lambda: growth < adventurous, "growth < adventurous"), "`growth < adventurous` should be True.")
    expect.true(not compare(lambda: adventurous < cautious, "adventurous < cautious"), "`adventurous < cautious` should be False.")
    expect.true(
        not compare(lambda: balanced < profile(s, "Balanced"), "balanced < balanced"),
        "A profile is not less than an equal one.",
    )


@check(
    "sorted, min and max work on a list of profiles",
    concept="py.dunder_methods",
    feedback="`sorted`, `min` and `max` need only `<`, which is `__lt__`. If sorting raises a TypeError, "
    "`__lt__` is missing or does not return True or False.",
)
def sorting(s):
    order = ["Growth", "Cautious", "Adventurous", "Balanced", "Cautious"]
    profiles = [profile(s, name) for name in order]
    try:
        ranked = sorted(profiles)
        riskiest = max(profiles)
        safest = min(profiles)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"Sorting a list of profiles raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.equal(
        names(ranked), ["Cautious", "Cautious", "Balanced", "Growth", "Adventurous"], what="the names of sorted(profiles)"
    )
    expect.equal(name_of(riskiest, "max(profiles)"), "Adventurous", what="max(profiles).name")
    expect.equal(name_of(safest, "min(profiles)"), "Cautious", what="min(profiles).name")
    expect.equal(names(profiles), order, what="the names of the original list after sorted(profiles)")
