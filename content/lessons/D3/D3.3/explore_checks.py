from qcheck import check, expect

@check('Compute combined Gini for three zeroes and two ones.', id="e1", concept='ml.tree_splitting')
def e1(s):
    got=s.var('parent_gini')
    expect.close(float(got), 0.48, rel=1e-5, tol=1e-5, what='parent_gini')

@check('Weight each child impurity.', id="e2", concept='ml.tree_pruning')
def e2(s):
    got=s.var('weighted_child_gini')
    expect.close(float(got), 0.266667, rel=1e-5, tol=1e-5, what='weighted_child_gini')

@check('The split reduces impurity.', id="e3", concept='ml.tree_pruning')
def e3(s):
    got=s.var('gain_positive')
    expect.true(got is True, "Apply the concept to set gain_positive.")
