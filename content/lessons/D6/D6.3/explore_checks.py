from qcheck import check, expect
@check("Use the committee parameter",id="e1",concept="ml.voting")
def parameter(s): expect.equal(s.var("parameter"),0.5,what="parameter")
@check("Compute the named combination",id="e2",concept="ml.voting")
def result(s): expect.equal(s.var("result"),{'mean': [0.5333333333333333, 0.4666666666666667], 'label': 1},what="result")
@check("Vary the committee",id="e3",concept="ml.error_correlation")
def sensitivity(s): expect.true(s.var("sensitivity")!=s.var("result"),"use a second parameter")
@check("State the model limit",id="e4",concept="ml.voting")
def limitation(s): expect.true(len(str(s.var("limitation")).split())>=5,"state a limit")
