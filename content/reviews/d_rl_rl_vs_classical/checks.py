from qcheck import check, expect

@check("The rl.rl_vs_classical mechanism is correct", concept='rl.rl_vs_classical')
def mechanism(s):
    got=s.call('review_rebalance_cost', [0.6, 0.4], [0.5, 0.5], 0.001)
    expect.close(got['turnover'], 0.09999999999999998, tol=1e-8, what='turnover')

@check("A second scale preserves the rl.rl_vs_classical definition", category="numerical", concept='rl.rl_vs_classical')
def second_scale(s):
    got=s.call('review_rebalance_cost', [1, 0], [1, 0], 0)
    expect.close(got['one_way'], 0, tol=1e-8, what='one_way')

@check("The review rejects an unusable boundary case", category="edge", concept='rl.rl_vs_classical')
def edge(s):
    expect.raises(ValueError, s.fn('review_rebalance_cost'), *([1], [0.5], 0.1))
