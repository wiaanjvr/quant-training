from qcheck import check, expect
@check("Use the committee parameter",id="e1",concept="ml.ensemble_weights")
def parameter(s): expect.equal(s.var("parameter"),0.0,what="parameter")
@check("Compute the named combination",id="e2",concept="ml.ensemble_weights")
def result(s): expect.equal(s.var("result"),0.0,what="result")
@check("Vary the committee",id="e3",concept="ml.ensemble_cost")
def sensitivity(s): expect.true(s.var("sensitivity")!=s.var("result"),"use a second parameter")
@check("State the model limit",id="e4",concept="ml.ensemble_weights")
def limitation(s): expect.true(len(str(s.var("limitation")).split())>=5,"state a limit")
