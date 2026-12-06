from qcheck import check, expect
@check("Use the committee parameter",id="e1",concept="ml.adaboost")
def parameter(s): expect.equal(s.var("parameter"),0.25,what="parameter")
@check("Compute the named combination",id="e2",concept="ml.adaboost")
def result(s): expect.equal(s.var("result"),[0.16666666666666666, 0.3333333333333333, 0.16666666666666666, 0.3333333333333333],what="result")
@check("Vary the committee",id="e3",concept="ml.boosting_bias_variance")
def sensitivity(s): expect.true(s.var("sensitivity")!=s.var("result"),"use a second parameter")
@check("State the model limit",id="e4",concept="ml.adaboost")
def limitation(s): expect.true(len(str(s.var("limitation")).split())>=5,"state a limit")
