from qcheck import check, expect

@check('Fully labelled examples are supervised.', id="e1", concept='ml.learning_paradigms')
def e1(s):
    got=s.var('paradigm_all')
    expect.equal(got, 'supervised', what='paradigm_all')

@check('Some labels permit a semi-supervised frame.', id="e2", concept='ml.problem_framing')
def e2(s):
    got=s.var('paradigm_partial')
    expect.equal(got, 'semi-supervised', what='paradigm_partial')

@check('Sequential actions and rewards imply reinforcement learning.', id="e3", concept='ml.baselines')
def e3(s):
    got=s.var('paradigm_actions')
    expect.equal(got, 'reinforcement', what='paradigm_actions')
