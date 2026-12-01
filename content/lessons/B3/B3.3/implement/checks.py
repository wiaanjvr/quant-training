from qcheck import check, expect

S, F, PRIOR = 0.75, 0.08, 0.02


def joint_table(prior, s, f):
    """The four cells of the 2 x 2 table, from which every answer is read off directly."""
    return {"flag_bad": prior * s, "flag_ok": (1 - prior) * f, "clear_bad": prior * (1 - s), "clear_ok": (1 - prior) * (1 - f)}


def reference_posterior(prior, s, f):
    t = joint_table(prior, s, f)
    return t["flag_bad"] / (t["flag_bad"] + t["flag_ok"])


@check("P(flag) for Brightwater is 0.0934", concept="prob.bayes",
       feedback="A flag comes from a misstated company (sensitivity times prior) or from a sound one (false-positive "
       "rate times one minus the prior). Add the two routes: the law of total probability.")
def flag(s):
    t = joint_table(PRIOR, S, F)
    expect.close(s.call("prob_flag", PRIOR, S, F), t["flag_bad"] + t["flag_ok"], kind="closed_form",
                 what="prob_flag(0.02, 0.75, 0.08)")


@check("P(misstated | flag) for Brightwater is about 0.1606", concept="prob.bayes",
       feedback="Of all the flags, the share that came from misstated companies: sensitivity times prior, divided by "
       "P(flag). The sensitivity alone, 0.75, answers the reverse question, P(flag | misstated).")
def brightwater(s):
    expect.close(s.call("posterior", PRIOR, S, F), reference_posterior(PRIOR, S, F), kind="closed_form",
                 what="posterior(0.02, 0.75, 0.08)")


@check("The posterior moves with the base rate", concept="prob.base_rates",
       feedback="The same screen gives very different posteriors in different populations. If only some of these "
       "are right, check that the prior enters both the top and the bottom of the fraction.")
def base_rates(s):
    for prior in (0.005, 0.05, 0.10, 0.30):
        expect.close(s.call("posterior", prior, S, F), reference_posterior(prior, S, F), kind="closed_form",
                     what=f"posterior({prior}, 0.75, 0.08)")


@check("A prior of 0 stays 0 and a prior of 1 stays 1", category="edge", concept="prob.bayes",
       feedback="With no misstated companies in the population, no flag can find one; with nothing but misstated "
       "companies, every flag is real. Certainty is not moved by evidence.")
def certain(s):
    expect.close(s.call("posterior", 0.0, S, F), 0.0, kind="closed_form", what="posterior(0.0, 0.75, 0.08)")
    expect.close(s.call("posterior", 1.0, S, F), 1.0, kind="closed_form", what="posterior(1.0, 0.75, 0.08)")
    expect.close(s.call("update", 0.0, [9.375, 10.0]), 0.0, kind="closed_form", what="update(0.0, [9.375, 10.0])")
    expect.close(s.call("update", 1.0, [0.25]), 1.0, kind="closed_form", what="update(1.0, [0.25])")


@check("Odds and probabilities convert both ways", concept="prob.odds_updating",
       feedback="Odds are p / (1 - p): a probability of 0.2 is odds of 0.25, one in favour for every four against. "
       "Odds o go back to the probability o / (1 + o).")
def odds(s):
    expect.close(s.call("to_odds", 0.2), 0.25, kind="closed_form", what="to_odds(0.2)")
    expect.close(s.call("to_odds", 0.0), 0.0, kind="closed_form", what="to_odds(0.0)")
    expect.close(s.call("to_probability", 0.25), 0.2, kind="closed_form", what="to_probability(0.25)")
    expect.close(s.call("to_probability", s.call("to_odds", 0.73)), 0.73, kind="closed_form",
                 what="to_probability(to_odds(0.73))")


@check("update with one flag agrees with posterior", concept="prob.odds_updating",
       feedback="Bayes' theorem in odds form: posterior odds = prior odds times the likelihood ratio "
       "sensitivity / false-positive rate. Convert the prior to odds, multiply, and convert back.")
def one_flag(s):
    expect.close(s.call("update", PRIOR, [S / F]), reference_posterior(PRIOR, S, F), kind="closed_form",
                 what="update(0.02, [0.75 / 0.08])")


@check("Several pieces of evidence: order does not matter, and a ratio of 1 changes nothing", category="numerical",
       concept="prob.odds_updating",
       feedback="Each piece of evidence multiplies the odds by its ratio, so the order is irrelevant and a ratio of "
       "1 leaves them alone. A ratio below 1, evidence against, must lower the probability.")
def several(s):
    prior_odds = PRIOR / (1 - PRIOR)
    expected = prior_odds * 9.375 * 10 / (1 + prior_odds * 9.375 * 10)
    expect.close(s.call("update", PRIOR, [9.375, 10.0]), expected, kind="closed_form", what="update(0.02, [9.375, 10.0])")
    expect.close(s.call("update", PRIOR, [10.0, 9.375]), expected, kind="closed_form", what="update(0.02, [10.0, 9.375])")
    expect.close(s.call("update", 0.3, [1.0]), 0.3, kind="closed_form", what="update(0.3, [1.0])")
    expect.close(s.call("update", 0.3, []), 0.3, kind="closed_form", what="update(0.3, [])")
    against = s.call("update", 0.3, [0.25 / 0.92])
    expect.close(against, (0.3 / 0.7 * 0.25 / 0.92) / (1 + 0.3 / 0.7 * 0.25 / 0.92), kind="closed_form",
                 what="update(0.3, [0.25 / 0.92])")


@check("The two routes to the answer agree for any screen", category="numerical", concept="prob.bayes",
       feedback="`posterior(prior, s, f)` and `update(prior, [s / f])` are the same theorem written two ways. If "
       "they disagree for some inputs, one of them has a term in the wrong place.")
def agree(s):
    for prior, sens, fpr in [(0.01, 0.9, 0.05), (0.4, 0.6, 0.3), (0.15, 0.2, 0.01), (0.5, 0.5, 0.5)]:
        a = s.call("posterior", prior, sens, fpr)
        b = s.call("update", prior, [sens / fpr])
        expect.close(a, reference_posterior(prior, sens, fpr), kind="closed_form", what=f"posterior({prior}, {sens}, {fpr})")
        expect.close(b, a, kind="closed_form", what=f"update({prior}, [{sens} / {fpr}])")
