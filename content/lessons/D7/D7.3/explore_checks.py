from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_probability')
    expect.close(got, 0.5890404340586651, tol=1e-8, what='observed_probability')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_loss')
    expect.close(got, 0.5292604490302842, tol=1e-8, what='observed_loss')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_grad_weights')
    expect.equal(got, [-0.3287676527530679, -0.12328786978240046], what='observed_grad_weights')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_grad_bias')
    expect.close(got, -0.41095956594133487, tol=1e-8, what='observed_grad_bias')
