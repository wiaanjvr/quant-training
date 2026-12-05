from qcheck import check, expect

@check("Cosine similarity is exact", concept="ai.embeddings")
def primary(s):
    got=s.call("implement_e1_4",[1.0,0.0],[1.0,0.0])
    expect.close(got["cosine_similarity"],1.0,kind="numerical",what="cosine_similarity")

@check("Invalid vectors are rejected", category="edge", concept="ai.embeddings")
def invalid(s):
    expect.raises(ValueError,s.fn("implement_e1_4"),[0.0],[0.0])

@check("The result remains auditable", category="quality", concept="ai.embeddings")
def complete(s):
    expect.true(callable(s.fn("implement_e1_4")), "The interface must remain callable.")

@check("Hidden check", hidden=True, category="correctness", concept="ai.cosine_similarity", feedback="Divide the vector dot product by both vector magnitudes.")
def hidden(s):
    got=s.call("implement_e1_4",[1.0,0.0],[0.0,1.0])
    expect.close(got["cosine_similarity"],0.0,kind="numerical",what="cosine_similarity")
