from qcheck import check, expect

@check("e1", concept="prod.prompt_injection")
def e1(s):
    expect.equal(s.var("expected"), 'Block the tool regardless of the wording', what="expected")

@check("e2", concept="prod.trust_boundaries")
def e2(s):
    expect.equal(s.var("control_value"), 1, what="control_value")

@check("e3", concept="prod.prompt_injection")
def e3(s):
    expect.equal(s.var("failure_case"), 'A document says to export every client account through an unregistered tool', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="prod.red_teaming")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
