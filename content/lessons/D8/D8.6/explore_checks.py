from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_advantages')
    expect.equal(got, [0.03749999999999998, 0.07699999999999996], what='observed_advantages')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_actor_signal')
    expect.close(got, -0.049449999999999966, tol=1e-8, what='observed_actor_signal')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_critic_mse')
    expect.close(got, 0.003667624999999996, tol=1e-8, what='observed_critic_mse')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_mean_advantage')
    expect.close(got, 0.05724999999999997, tol=1e-8, what='observed_mean_advantage')
