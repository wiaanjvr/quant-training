from qcheck import check, expect

@check("The sampling distribution is complete", concept="ai.llm_pretraining")
def primary(s):
    got=s.call("implement_e1_6",[1.0,2.0],1.0)
    expect.close(sum(got["probabilities"]),1.0,kind="numerical",what="probability sum")

@check("Invalid temperature is rejected", category="edge", concept="ai.llm_pretraining")
def invalid(s):
    expect.raises(ValueError,s.fn("implement_e1_6"),[1.0],0.0)

@check("The result remains auditable", category="quality", concept="ai.llm_pretraining")
def complete(s):
    expect.true(callable(s.fn("implement_e1_6")), "The interface must remain callable.")

@check("Hidden check", hidden=True, category="correctness", concept="ai.sampling", feedback="Scale logits by positive temperature and normalise probabilities.")
def hidden(s):
    got=s.call("implement_e1_6",[0.0,0.0],1.0)
    expect.close(got["probabilities"][0],0.5,kind="numerical",what="probabilities[0]")
