from qcheck import check, expect, short

BALANCED = {"Equities": 0.50, "Bonds": 0.35, "Property": 0.10, "Cash": 0.05}
TOO_MUCH = {"Equities": 0.55, "Bonds": 0.34, "Property": 0.10, "Cash": 0.05}


def refusal(s, name, *args, what=None):
    """Call a function that should refuse its input and return the message of the ValueError it raised."""
    return str(expect.raises(ValueError, s.fn(name), *args, what=what))


@check("target_amounts: weight times value for each asset class", concept="py.validation")
def amounts(s):
    what = "target_amounts(balanced, 2_000_000)"
    result = s.call("target_amounts", BALANCED, 2_000_000)
    expect.is_type(result, dict, what=what)
    expect.equal(sorted(result), ["Bonds", "Cash", "Equities", "Property"], what=f"sorted({what})")
    for asset_class, amount in [("Equities", 1_000_000.0), ("Bonds", 700_000.0), ("Property", 200_000.0), ("Cash", 100_000.0)]:
        expect.close(result[asset_class], amount, tol=1e-6, what=f'{what}["{asset_class}"]')


@check(
    "target_amounts: weights adding up to 1.04 raise ValueError",
    concept="py.validation",
    feedback="Nothing fails by itself here: the function would cheerfully allocate 104% of the client's "
    "money. Add up the weights before computing anything and raise if the total is not 1.",
)
def over_allocated(s):
    refusal(s, "target_amounts", TOO_MUCH, 2_000_000, what="target_amounts(weights adding up to 1.04, 2_000_000)")
    under = {"Equities": 0.60, "Bonds": 0.399}
    refusal(s, "target_amounts", under, 2_000_000, what="target_amounts(weights adding up to 0.999, 2_000_000)")


@check(
    "target_amounts: float noise in the total is not a reason to refuse",
    category="numerical",
    concept="py.validation",
    feedback="0.1 + 0.2 + 0.7 is 0.9999999999999999 in floating point. A rule written as `total != 1` "
    "refuses a perfectly good model. Compare within the tolerance in the brief: `abs(total - 1) > 0.0001`.",
)
def float_noise(s):
    result = s.call("target_amounts", {"Equities": 0.1, "Bonds": 0.2, "Cash": 0.7}, 500_000)
    expect.is_type(result, dict, what='target_amounts({"Equities": 0.1, "Bonds": 0.2, "Cash": 0.7}, 500_000)')
    expect.close(result.get("Cash"), 350_000.0, tol=1e-6, what="the Cash amount")
    thirds = {"Equities": 0.3333, "Bonds": 0.3333, "Cash": 0.33335}
    result = s.call("target_amounts", thirds, 900_000)
    expect.is_type(result, dict, what="target_amounts for weights adding up to 0.99995")


@check(
    "target_amounts: a weight outside 0 to 1 raises ValueError naming the asset class",
    category="edge",
    concept="py.validation",
    feedback="These weights add up to exactly 1, so the total alone does not catch them: one asset class "
    "is negative and the others make up for it. Test each weight as well, and put the asset class in "
    "the message so that the adviser knows which cell to look at.",
)
def impossible_weight(s):
    weights = {"Equities": 0.70, "Bonds": 0.40, "Cash": -0.10}
    what = 'target_amounts({"Equities": 0.70, "Bonds": 0.40, "Cash": -0.10}, 2_000_000)'
    message = refusal(s, "target_amounts", weights, 2_000_000, what=what)
    expect.true(
        "Cash" in message,
        f"`{what}` raised ValueError with the message {message!r}. The message should name the asset "
        "class whose weight is impossible, Cash.",
    )
    geared = {"Equities": 1.25, "Cash": -0.25}
    refusal(s, "target_amounts", geared, 2_000_000, what='target_amounts({"Equities": 1.25, "Cash": -0.25}, 2_000_000)')


@check("target_amounts: an empty model and a non-positive portfolio value are refused", category="edge", concept="py.validation")
def nothing_to_allocate(s):
    refusal(s, "target_amounts", {}, 2_000_000, what="target_amounts({}, 2_000_000)")
    refusal(s, "target_amounts", BALANCED, 0, what="target_amounts(balanced, 0)")
    refusal(s, "target_amounts", BALANCED, -50_000, what="target_amounts(balanced, -50_000)")


@check("proposal_amounts: every model's amounts when every model is sound", concept="py.exceptions")
def whole_sheet(s):
    models = {"Cautious": {"Equities": 0.25, "Bonds": 0.60, "Cash": 0.15}, "Balanced": BALANCED}
    what = "proposal_amounts(models, 1_000_000)"
    result = s.call("proposal_amounts", models, 1_000_000)
    expect.is_type(result, dict, what=what)
    expect.equal(sorted(result), ["Balanced", "Cautious"], what=f"sorted({what})")
    expect.is_type(result["Cautious"], dict, what=f'{what}["Cautious"]')
    expect.close(result["Cautious"].get("Bonds"), 600_000.0, tol=1e-6, what=f'{what}["Cautious"]["Bonds"]')
    expect.close(result["Balanced"].get("Equities"), 500_000.0, tol=1e-6, what=f'{what}["Balanced"]["Equities"]')


@check(
    "proposal_amounts: one bad model stops the pack, and the error says which model and why",
    concept="py.exceptions",
    feedback="This is the stop policy, not skip-and-record: a proposal with a model missing must not be "
    "produced. Catch the `ValueError` from `target_amounts` only in order to raise it again with the "
    "model's name in front: `raise ValueError(f\"{name}: {error}\") from error`.",
)
def names_the_model(s):
    models = {"Cautious": {"Equities": 0.25, "Bonds": 0.60, "Cash": 0.15}, "Balanced": TOO_MUCH, "Growth": {"Equities": 1.0}}
    what = "proposal_amounts(models, 1_000_000), where Balanced adds up to 1.04"
    message = refusal(s, "proposal_amounts", models, 1_000_000, what=what)
    reason = refusal(s, "target_amounts", TOO_MUCH, 1_000_000)
    expect.true(
        message.startswith("Balanced:"),
        f"`{what}` raised ValueError with the message {message!r}. The message should begin with the "
        "name of the model that was refused: `Balanced: ...`.",
    )
    expect.true(
        reason in message,
        f"`{what}` raised ValueError with the message {message!r}. After the model's name it should give "
        f"the reason `target_amounts` raised: {short(reason)}.",
    )
