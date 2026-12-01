import copy

import pandas as pd

import aldermoor_model as am
from qcheck import check, expect, short

BASE = {"growth": 0.06, "ebitda_margin": 0.225, "da_pct": 0.049, "capex_pct": 0.045, "nwc_pct": 0.067,
        "tax_rate": 0.245, "wacc": 0.085, "terminal_growth": 0.03}  # research's base case, as published

SCENARIOS = {
    "bear": {"growth": 0.02, "ebitda_margin": 0.20, "capex_pct": 0.05, "wacc": 0.095, "terminal_growth": 0.02},
    "base": {},
    "bull": {"growth": 0.08, "ebitda_margin": 0.245, "wacc": 0.08, "terminal_growth": 0.035},
}
ODDS = {"bear": 0.25, "base": 0.5, "bull": 0.25}
KEYS = ["probability_of_loss", "table", "weighted_value", "worst"]


def value(overrides, model=am.value_per_share, base=None):
    drivers = copy.deepcopy(base if base is not None else BASE)
    for key, v in overrides.items():
        drivers[key] = v
    return model(drivers)


def summary_of(s, scenarios=None, odds=None, model=am.value_per_share, base=None, price=am.PRICE, what="scenario_summary(value_per_share, BASE, scenarios, odds, PRICE)"):
    result = s.call("scenario_summary", model, copy.deepcopy(base or BASE), copy.deepcopy(scenarios or SCENARIOS),
                    copy.deepcopy(odds or ODDS), price)
    expect.is_type(result, dict, what=what)
    expect.true(sorted(result) == KEYS, f"`{what}` should return a dict with the keys table, weighted_value, "
                f"probability_of_loss and worst, but its keys are {short(sorted(result))}.")
    expect.is_type(result["table"], pd.DataFrame, what=what + '["table"]')
    expect.true(list(result["table"].columns) == ["value", "upside", "probability"],
                f"`{what}[\"table\"]` should have the columns value, upside and probability, but it has "
                f"{short(list(result['table'].columns))}.")
    return result


def refuses(s, scenarios, odds, what, words, base=None):
    error = expect.raises(ValueError, s.fn("scenario_summary"), am.value_per_share, copy.deepcopy(base or BASE),
                          scenarios, odds, am.PRICE, what=what)
    message = str(error).lower()
    expect.true(any(w in message for w in words),
                f"`{what}` raised ValueError, as it should, but its message ({short(str(error))}) does not say what "
                f"was wrong. Name the {words[0]}.")


@check("The committee's three scenarios: values, upside and odds", concept="val.scenarios",
       feedback="Each scenario is the base case with only the drivers it names replaced: `{**base, **overrides}`. "
       "Upside is value over price, less one, as a decimal.")
def table(s):
    result = summary_of(s)
    t = result["table"]
    expect.equal(list(t.index), ["bear", "base", "bull"], what='scenario_summary(...)["table"].index')
    for name, overrides in SCENARIOS.items():
        v = value(overrides)
        expect.close(t.loc[name, "value"], v, rel=1e-9, what=f'scenario_summary(...)["table"].loc["{name}", "value"]')
        expect.close(t.loc[name, "upside"], v / am.PRICE - 1, rel=1e-9, what=f'scenario_summary(...)["table"].loc["{name}", "upside"]')
        expect.close(t.loc[name, "probability"], ODDS[name], tol=1e-12, what=f'scenario_summary(...)["table"].loc["{name}", "probability"]')


@check("Weighted value, probability of loss and the worst scenario", concept="val.scenarios",
       feedback="The weighted value is the sum of each scenario's value times its probability. The probability of "
       "loss adds the probabilities of the scenarios valued below the price. The worst is the name, not the value.")
def summary(s):
    result = summary_of(s)
    values = {n: value(o) for n, o in SCENARIOS.items()}
    expect.close(result["weighted_value"], sum(values[n] * ODDS[n] for n in ODDS), rel=1e-9, what='scenario_summary(...)["weighted_value"]')
    expect.close(result["probability_of_loss"], 0.25, tol=1e-12, what='scenario_summary(...)["probability_of_loss"]')
    expect.equal(str(result["worst"]), "bear", what='scenario_summary(...)["worst"]')


@check("A misspelt driver is refused, not ignored", category="edge", concept="val.scenarios",
       feedback="The model reads only the keys it knows, so `{\"wac\": 0.095}` would value the base case under a "
       "bear-case label. Compare each scenario's keys with `base`'s before valuing anything.")
def typo(s):
    scenarios = {"bear": {"wac": 0.095, "growth": 0.02}, "base": {}}
    refuses(s, scenarios, {"bear": 0.5, "base": 0.5}, 'scenario_summary(..., {"bear": {"wac": 0.095, ...}, ...}, ...)', ["wac", "driver"])


@check("Probabilities that do not add up to one are refused", category="edge", concept="val.scenarios",
       feedback="Add the probabilities and compare the sum with 1 within 1e-9. Odds of 0.3, 0.5 and 0.25 inflate "
       "every weighted figure by 5% and look entirely plausible on a page.")
def bad_sum(s):
    refuses(s, copy.deepcopy(SCENARIOS), {"bear": 0.3, "base": 0.5, "bull": 0.25},
            "scenario_summary(..., odds adding up to 1.05, ...)", ["probabilit", "sum", "add"])


@check("The arguments are not changed", category="quality", concept="py.functions",
       feedback="Build each scenario's drivers as a new dict, `{**base, **overrides}`; `base.update(overrides)` "
       "carries the bear case into every scenario after it and changes the caller's base case.")
def no_mutation(s):
    s.expect_no_mutation("scenario_summary", am.value_per_share, dict(BASE), copy.deepcopy(SCENARIOS), dict(ODDS), am.PRICE)


@check("Hidden check", hidden=True, category="edge", concept="val.scenarios",
       feedback="A hidden case gives probabilities that name a scenario that does not exist, or leave one out, or "
       "include a negative one while still adding up to one. Each must be refused with a ValueError.")
def bad_odds(s):
    scenarios = copy.deepcopy(SCENARIOS)
    for odds in [{"bear": 0.25, "base": 0.75}, {"bear": 0.25, "base": 0.5, "boom": 0.25},
                 {"bear": -0.25, "base": 1.0, "bull": 0.25}]:
        expect.raises(ValueError, s.fn("scenario_summary"), am.value_per_share, dict(BASE), copy.deepcopy(scenarios), odds, am.PRICE,
                      what="scenario_summary with mismatched or negative probabilities")


@check("Hidden check", hidden=True, category="edge", concept="val.sensitivity_tables",
       feedback="A hidden case includes a scenario the model cannot value: its discount rate is not above its "
       "terminal growth. The model raises ValueError; yours must raise one that names the scenario, so that the "
       "committee knows which story broke.")
def cannot_value(s):
    scenarios = {"base": {}, "deflation": {"wacc": 0.03, "terminal_growth": 0.035}}
    error = expect.raises(ValueError, s.fn("scenario_summary"), am.value_per_share, dict(BASE), scenarios,
                          {"base": 0.9, "deflation": 0.1}, am.PRICE, what="scenario_summary with an unvaluable scenario")
    expect.true("deflation" in str(error), f"The ValueError should name the scenario 'deflation'; its message is {short(str(error))}.")


@check("Hidden check", hidden=True, concept="val.value_drivers",
       feedback="A hidden case uses another model, another base case and four scenarios in a different order, "
       "with two below the price. Nothing about Aldermoor, or about three scenarios, belongs in the function.")
def other_model(s):
    def model(d):
        return 50.0 * d["volume"] * d["margin"] / d["rate"]
    base = {"volume": 1.0, "margin": 0.2, "rate": 0.1}
    scenarios = {"upside": {"volume": 1.3}, "slump": {"volume": 0.7, "margin": 0.15}, "flat": {},
                 "squeeze": {"margin": 0.16, "rate": 0.11}}
    odds = {"upside": 0.2, "slump": 0.2, "flat": 0.4, "squeeze": 0.2}
    result = summary_of(s, scenarios, odds, model=model, base=base, price=95.0, what="scenario_summary(model, base, four scenarios, odds, 95.0)")
    values = {n: value(o, model, base) for n, o in scenarios.items()}
    expect.equal(list(result["table"].index), list(scenarios), what="the table's index")
    expect.close(result["weighted_value"], sum(values[n] * odds[n] for n in odds), rel=1e-9, what="the weighted value")
    expect.close(result["probability_of_loss"], sum(odds[n] for n in odds if values[n] < 95.0), tol=1e-12, what="the probability of loss")
    expect.equal(str(result["worst"]), min(values, key=values.get), what="the worst scenario")


@check("Your script leaves research's base case as it found it", category="quality", concept="py.functions",
       feedback="After your file has run, `aldermoor_model.BASE` must still hold the published base case. A "
       "function that writes into the dict it was given changes it for every later caller, including the next "
       "valuation in the same loop.")
def base_untouched(s):
    expect.true(am.BASE == BASE, "After your file ran, `aldermoor_model.BASE` no longer holds the base case: something "
                f"changed it to {short(am.BASE)}.")
