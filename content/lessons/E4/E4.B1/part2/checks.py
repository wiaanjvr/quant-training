from qcheck import check, expect


@check("The implementation summary is exact", concept="agent.failure_taxonomy")
def summary(s):
    got=s.call("e4_b1_part2",[{"name":"A","score":0.82},{"name":"B","score":0.68},{"name":"C","score":0.70}])
    expect.equal(got["count"],3,what="count")
    expect.close(got["mean_score"],0.7333333333,kind="numerical",what="mean_score")
    expect.equal(got["ordered_names"],["A","C"],what="ordered_names")


@check("Empty input is rejected", category="edge", concept="agent.failure_taxonomy")
def empty(s):
    expect.raises(ValueError,s.fn("e4_b1_part2"),[])


@check("Malformed records are rejected", category="edge", concept="agent.failure_taxonomy")
def malformed(s):
    expect.raises(ValueError,s.fn("e4_b1_part2"),[{"name":"A","score":1.2}])


@check("Hidden check",hidden=True,category="quality",concept="agent.failure_taxonomy",
       feedback="Implementation checks must validate scores and preserve the specified input order.")
def hidden(s):
    got=s.call("e4_b1_part2",[{"name":"Low","score":0.69},{"name":"High","score":0.91}])
    expect.equal(got["ordered_names"],["High"],what="ordered_names")
