from qcheck import check, expect

@check("The miniature is reproducible", concept="ai.landscape")
def primary(s):
    got=s.call("e1_boss_mini_model",["bank cut dividend","regulator raised capital"],2026)
    expect.equal(got["count"],2,what="count")
    expect.equal(got["seed"],2026,what="seed")

@check("Empty input is rejected", category="edge", concept="ai.landscape")
def empty(s):
    expect.raises(ValueError,s.fn("e1_boss_mini_model"),[],2026)

@check("The fragment count is complete", category="quality", concept="ai.token_counting")
def complete(s):
    got=s.call("e1_boss_mini_model",["1,204,881"],7)
    expect.true(got["total_fragments"]>=1,"A text fragment count must be present.")

@check("Hidden check", hidden=True, category="correctness", concept="ai.landscape", feedback="Count text fragments deterministically and validate the positive seed.")
def hidden_one(s):
    got=s.call("e1_boss_mini_model",["a filing"],1)
    expect.equal(got["total_fragments"],2,what="total_fragments")

@check("Hidden edge check", hidden=True, category="edge", concept="ai.token_counting", feedback="Reject invalid seeds and empty text before counting.")
def hidden_two(s):
    expect.raises(ValueError,s.fn("e1_boss_mini_model"),[""],2026)
