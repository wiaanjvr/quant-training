from qcheck import check, expect


@check("Records become an ordered summary", concept="agent.failure_taxonomy")
def summary(s):
    got=s.call("apply_e4_6",[{"name":"A","score":0.82},{"name":"B","score":0.70},{"name":"C","score":0.61}])
    expect.equal(got["count"],3,what="count")
    expect.close(got["mean_score"],0.71,kind="numerical",what="mean_score")
    expect.equal(got["approved_names"],["A","B"],what="approved_names")


@check("Empty records are rejected", category="edge", concept="agent.failure_taxonomy")
def empty(s):
    expect.raises(ValueError,s.fn("apply_e4_6"),[])


@check("Malformed scores are rejected", category="edge", concept="agent.graceful_degradation")
def malformed(s):
    expect.raises(ValueError,s.fn("apply_e4_6"),[{"name":"A","score":float("nan")}])


@check("Hidden check",hidden=True,category="quality",concept="agent.failure_taxonomy",
       feedback="Validate each record and preserve approved names in input order.")
def hidden(s):
    got=s.call("apply_e4_6",[{"name":"Low","score":0.69},{"name":"High","score":0.90}])
    expect.equal(got["approved_names"],["High"],what="approved_names")
