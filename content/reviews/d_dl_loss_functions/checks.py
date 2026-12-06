from qcheck import check, expect

@check("The dl.loss_functions mechanism is correct", concept='dl.loss_functions')
def mechanism(s):
    got=s.call('review_regularised_loss', [0.2, -0.4], [0.5, 0.2], 0.1)
    expect.close(got['data_loss'], 0.10000000000000002, tol=1e-8, what='data_loss')

@check("A second scale preserves the dl.loss_functions definition", category="numerical", concept='dl.loss_functions')
def second_scale(s):
    got=s.call('review_regularised_loss', [1, 1], [], 0.2)
    expect.close(got['total'], 1.0, tol=1e-8, what='total')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.loss_functions')
def edge(s):
    expect.raises(ValueError, s.fn('review_regularised_loss'), *([], [], 0.1))
