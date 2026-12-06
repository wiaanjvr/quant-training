from qcheck import check, expect

@check("e1", concept="prod.online_evals")
def e1(s):
    expect.equal(s.var("expected"), 'Block until the slice gate passes', what="expected")

@check("e2", concept="prod.eval_ci")
def e2(s):
    expect.equal(s.var("control_value"), 90, what="control_value")

@check("e3", concept="prod.online_evals")
def e3(s):
    expect.equal(s.var("failure_case"), 'A poor long-document slice is hidden by a good aggregate rate', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="prod.feedback_loops")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
