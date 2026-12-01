import numpy as np
import pandas as pd

from qcheck import check, expect, short

_index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
_funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
_sgbe = _funds[_funds["fund_id"] == "SGBE"].set_index("date")["nav"]
REGIMES = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]


def fell(levels):
    x = levels.to_numpy()
    return pd.Series(x[1:] / x[:-1] - 1 < 0, index=levels.index[1:])


MOVES = pd.DataFrame({"equity_fell": fell(_index), "bond_fell": fell(_sgbe)})
COLUMNS = ["days", "p_equity", "p_bond", "p_both", "lift"]
STRESS = {"bear": 0.4, "high_volatility": 0.3, "calm": 0.2, "bull": 0.1}


def reference_view(moves, regimes):
    """Counts with numpy, regime by regime."""
    labels = regimes.reindex(moves.index).to_numpy()
    e, b = moves["equity_fell"].to_numpy(), moves["bond_fell"].to_numpy()
    rows = {}
    for r in sorted(set(labels)):
        m = labels == r
        pe, pb, pboth = e[m].mean(), b[m].mean(), (e & b)[m].mean()
        rows[r] = [int(m.sum()), pe, pb, pboth, pboth / (pe * pb)]
    return pd.DataFrame.from_dict(rows, orient="index", columns=COLUMNS)


VIEW = reference_view(MOVES, REGIMES)
HISTORY = (VIEW["days"] / VIEW["days"].sum()).to_dict()


def total(view, column, weights):
    return sum(view.loc[r, column] * w for r, w in weights.items())


def player_view(s, moves, regimes, what="regime_view(moves, regimes)"):
    got = s.call("regime_view", moves, regimes)
    expect.true(isinstance(got, pd.DataFrame), f"`{what}` should return a DataFrame, but it returned {short(got)}.")
    expect.true(list(got.columns) == COLUMNS, f"`{what}` should have the columns {COLUMNS}, in that order, but it has "
                f"{list(got.columns)}.")
    return got


@check("regime_view: one sorted row per regime, the right counts and probabilities", concept="prob.conditional",
       feedback="Line the labels up with the days in `moves`, then within each regime take the share of its days on "
       "which each event happened. The lift is p_both over the product of p_equity and p_bond.")
def view_values(s):
    got = player_view(s, MOVES, REGIMES)
    expect.true(list(got.index) == list(VIEW.index), f"`regime_view(moves, regimes)` should be indexed by "
                f"{list(VIEW.index)}, but it is indexed by {list(got.index)}.")
    expect.true(int(got["days"].sum()) == len(MOVES), f"The regimes should account for the {len(MOVES)} days in "
                f"`moves`, but the days add up to {int(got['days'].sum())}.")
    for r in VIEW.index:
        for c in COLUMNS:
            expect.close(got.loc[r, c], float(VIEW.loc[r, c]), kind="closed_form", what=f'regime_view(moves, regimes).loc["{r}", "{c}"]')


@check("Weighting by each regime's share of days gives back the overall probabilities", concept="prob.total_probability",
       feedback="The regimes partition the days, so P(event) is the sum over regimes of P(event | regime) times "
       "P(regime). With historical weights this must reproduce the plain frequencies over all 782 days.")
def total_probability(s):
    view = player_view(s, MOVES, REGIMES)
    for column, overall in [("p_equity", MOVES["equity_fell"].mean()), ("p_bond", MOVES["bond_fell"].mean()),
                            ("p_both", (MOVES["equity_fell"] & MOVES["bond_fell"]).mean())]:
        expect.close(s.call("scenario_probability", view, column, HISTORY), float(overall), kind="closed_form",
                     what=f'scenario_probability(view, "{column}", historical weights)')


@check("Ingrid's stress scenario", concept="prob.total_probability",
       feedback="Weight each regime's probability of both falling by the scenario's probability for that regime, "
       "and add them up.")
def stress(s):
    view = player_view(s, MOVES, REGIMES)
    expect.close(s.call("scenario_probability", view, "p_both", STRESS), float(total(VIEW, "p_both", STRESS)),
                 kind="closed_form", what='scenario_probability(view, "p_both", STRESS)')


@check("A regime the weights leave out has weight 0", category="edge", concept="prob.total_probability",
       feedback="A scenario that is certain to be a bear market gives each event its probability within the bear "
       "regime. Regimes not mentioned in `weights` contribute nothing.")
def all_bear(s):
    view = player_view(s, MOVES, REGIMES)
    expect.close(s.call("scenario_probability", view, "p_both", {"bear": 1.0}), float(VIEW.loc["bear", "p_both"]),
                 kind="closed_form", what='scenario_probability(view, "p_both", {"bear": 1.0})')


@check("P(bond fell | equity fell): history and the stress scenario", concept="prob.conditional",
       feedback="A conditional probability is P(both) / P(equity fell). Build the top and the bottom separately, "
       "each by total probability with the scenario's weights. Averaging each regime's own conditional probability "
       "with the scenario weights gives the wrong number, because equity-down days are not spread over the regimes "
       "the way all days are.")
def conditional(s):
    view = player_view(s, MOVES, REGIMES)
    overall = (MOVES["equity_fell"] & MOVES["bond_fell"]).sum() / MOVES["equity_fell"].sum()
    expect.close(s.call("scenario_conditional", view, HISTORY), float(overall), kind="closed_form",
                 what="scenario_conditional(view, historical weights)")
    expect.close(s.call("scenario_conditional", view, STRESS),
                 float(total(VIEW, "p_both", STRESS) / total(VIEW, "p_equity", STRESS)), kind="closed_form",
                 what="scenario_conditional(view, STRESS)")


@check("Weights that do not add up to 1 raise ValueError", category="edge", concept="prob.sample_space",
       feedback="A scenario is a probability distribution over the regimes, so its weights must add up to 1.")
def bad_sum(s):
    view = player_view(s, MOVES, REGIMES)
    expect.raises(ValueError, s.fn("scenario_probability"), view, "p_both", {"bear": 0.5, "bull": 0.4},
                  what='scenario_probability(view, "p_both", {"bear": 0.5, "bull": 0.4})')
    expect.raises(ValueError, s.fn("scenario_conditional"), view, {"bear": 0.7, "calm": 0.7},
                  what='scenario_conditional(view, {"bear": 0.7, "calm": 0.7})')


@check("moves is not modified", category="quality", concept="ds.pandas_filtering",
       feedback="Join and add columns on a new frame. Adding a column to `moves` in place changes the caller's data.")
def unchanged(s):
    s.expect_no_mutation("regime_view", MOVES.copy(), REGIMES.copy())


@check("Hidden check", hidden=True, category="edge", concept="prob.sample_space",
       feedback="A hidden case passes regime labels in a different order from the moves, with labels for dates that "
       "have no move, including a regime that never occurs on those dates. Match labels to moves by date, and count "
       "only the days in `moves`.")
def alignment(s):
    extra = pd.Series(["crisis"], index=[pd.Timestamp("2023-10-31")])
    regimes = pd.concat([REGIMES, extra]).sample(frac=1.0, random_state=7).rename("regime")
    got = player_view(s, MOVES, regimes)
    expect.true(list(got.index) == list(VIEW.index), "regime_view included a regime with no days in moves.")
    for r in VIEW.index:
        for c in COLUMNS:
            expect.close(got.loc[r, c], float(VIEW.loc[r, c]), kind="closed_form", what=f"{r} {c}")


@check("Hidden check", hidden=True, category="edge", concept="prob.total_probability",
       feedback="A hidden case uses weights that add up to 1 but include a negative number, and weights for a "
       "regime that history never saw. Neither is a valid scenario: probabilities cannot be negative, and there is "
       "no evidence about a regime that never occurred.")
def invalid_weights(s):
    view = player_view(s, MOVES, REGIMES)
    expect.raises(ValueError, s.fn("scenario_probability"), view, "p_both", {"bear": 1.2, "bull": -0.2}, what="negative weight")
    expect.raises(ValueError, s.fn("scenario_probability"), view, "p_equity", {"bear": 0.5, "crisis": 0.5}, what="unknown regime")
    expect.raises(ValueError, s.fn("scenario_conditional"), view, {"bear": 0.5, "crisis": 0.5}, what="unknown regime")


@check("Hidden check", hidden=True, category="numerical", concept="prob.total_probability",
       feedback="A hidden case has two regimes in which equities fall at very different rates. P(bond fell | equity "
       "fell) must weight each regime by how often it produces an equity fall, which is what building P(both) and "
       "P(equity fell) separately does.")
def conditional_weights(s):
    days = pd.date_range("2026-01-05", periods=20, freq="B")
    moves = pd.DataFrame({"equity_fell": [True] * 9 + [False] + [True] + [False] * 9,
                          "bond_fell": [True] + [False] * 9 + [True] + [False] * 9}, index=days)
    regimes = pd.Series(["slump"] * 10 + ["steady"] * 10, index=days, name="regime")
    view = player_view(s, moves, regimes, what="regime_view(toy moves, toy regimes)")
    weights = {"slump": 0.5, "steady": 0.5}
    expect.close(s.call("scenario_conditional", view, weights), 0.2, kind="closed_form", what="toy scenario")
