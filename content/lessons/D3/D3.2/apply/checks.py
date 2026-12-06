import math
from qcheck import check, expect

def nested_close(actual, expected, path="result"):
    if isinstance(expected, dict):
        expect.is_type(actual, dict, what=path)
        expect.equal(set(actual), set(expected), what=f"{path} keys")
        for key in expected:
            nested_close(actual[key], expected[key], f"{path}.{key}")
    elif isinstance(expected, (list, tuple)):
        expect.true(isinstance(actual, (list, tuple)) and len(actual) == len(expected), f"{path} length does not match")
        for index, (got, wanted) in enumerate(zip(actual, expected)):
            nested_close(got, wanted, f"{path}[{index}]")
    elif isinstance(expected, float):
        expect.true(isinstance(actual, (int, float)) and math.isclose(actual, expected, rel_tol=1e-8, abs_tol=1e-8), f"{path}: {actual!r} != {expected!r}")
    else:
        expect.equal(actual, expected, what=path)

@check("Visible apply case 1", category="correctness", concept='ml.naive_bayes')
def visible_1(s):
    nested_close(s.call('train_bernoulli_naive_bayes', *([[1, 0], [1, 1], [0, 0]], [1, 1, 0], [[1, 0]], 1.0, 0.5)), {'priors': {0: 0.4, 1: 0.6}, 'likelihoods': {0: [0.3333333333333333, 0.3333333333333333], 1: [0.75, 0.5]}, 'predictions': [1], 'probabilities': [0.7168141592920353]})

@check("Invalid domain input is rejected", category="edge", concept='ml.naive_bayes')
def invalid_input(s):
    expect.raises(ValueError, s.fn('train_bernoulli_naive_bayes'), *([[0]], [0], [[0]], 1.0, 0.5))

@check("The calculation is repeatable", category="quality", concept='ml.naive_bayes')
def repeatable(s):
    first = s.call('train_bernoulli_naive_bayes', *([[1, 0], [1, 1], [0, 0]], [1, 1, 0], [[1, 0]], 1.0, 0.5))
    expect.equal(first, s.call('train_bernoulli_naive_bayes', *([[1, 0], [1, 1], [0, 0]], [1, 1, 0], [[1, 0]], 1.0, 0.5)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.naive_bayes')
def documented(s):
    expect.true(s.has_docstring('train_bernoulli_naive_bayes'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.naive_bayes')
def unchanged(s):
    s.expect_no_mutation('train_bernoulli_naive_bayes', *([[1, 0], [1, 1], [0, 0]], [1, 1, 0], [[1, 0]], 1.0, 0.5))

@check("Hidden check", hidden=True, category='edge', concept='ml.class_imbalance', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('train_bernoulli_naive_bayes', *([[1], [0]], [1, 0], [[0], [1]], 1.0, 0.8)), {'priors': {0: 0.5, 1: 0.5}, 'likelihoods': {0: [0.3333333333333333], 1: [0.6666666666666666]}, 'predictions': [0, 0], 'probabilities': [0.3333333333333333, 0.6666666666666666]})
