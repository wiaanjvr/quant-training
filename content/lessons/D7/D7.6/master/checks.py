from qcheck import check, expect


@check("The model card contains the required evidence", concept="dl.weight_decay_early_stopping")
def card_shape(s):
    got = s.call("model_card_regularisation_dropout_and_batch_normalisation", 0.79, 0.72, seed=2026)
    for key in ("candidate", "baseline", "difference", "beats_baseline", "seed", "limitations"):
        expect.true(key in got, "MODEL_CARD is missing %r." % key)
    expect.close(got["difference"], 0.07, kind="numerical", what="difference")
    expect.true(got["beats_baseline"], "The candidate must be shown as better on this metric.")


@check("An exact tie is not presented as evidence of success", category="edge", concept="dl.weight_decay_early_stopping")
def tie(s):
    got = s.call("model_card_regularisation_dropout_and_batch_normalisation", 0.72, 0.72, seed=2026)
    expect.true(not got["beats_baseline"], "A tie is not a baseline win.")


@check("Invalid seed or negative candidate is rejected", category="quality", concept="dl.weight_decay_early_stopping")
def invalid(s):
    fn = s.fn("model_card_regularisation_dropout_and_batch_normalisation")
    expect.raises(ValueError, fn, -0.1, 0.7, seed=2026)


@check("Hidden check", hidden=True, category="correctness", concept="dl.weight_decay_early_stopping",
       feedback="Report the seed, the candidate and baseline, the difference and an honest limitation.")
def hidden_case(s):
    got = s.call("model_card_regularisation_dropout_and_batch_normalisation", 0.81, 0.75, seed=7)
    expect.equal(got["seed"], 7, what="seed")
    expect.close(got["difference"], 0.06, kind="numerical", what="difference")
