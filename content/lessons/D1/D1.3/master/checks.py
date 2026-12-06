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

@check("Visible master case 1", category="correctness", concept='ml.bias_variance')
def visible_1(s):
    nested_close(s.call('produce_bias_variance_review', *([{'name': 'linear', 'complexity': 1, 'train_curve': [0.2, 0.18], 'validation_curve': [0.21, 0.2], 'test_loss': 0.19}, {'name': 'tree', 'complexity': 6, 'train_curve': [0.12, 0.01], 'validation_curve': [0.13, 0.1], 'test_loss': 0.18}, {'name': 'small-tree', 'complexity': 3, 'train_curve': [0.15, 0.08], 'validation_curve': [0.16, 0.11], 'test_loss': 0.13}], 0.15)), {'curves': [{'name': 'linear', 'complexity': 1, 'final_train': 0.18, 'final_validation': 0.2, 'gap': 0.02, 'diagnosis': 'underfitting', 'test_loss': 0.19}, {'name': 'tree', 'complexity': 6, 'final_train': 0.01, 'final_validation': 0.1, 'gap': 0.09, 'diagnosis': 'overfitting', 'test_loss': 0.18}, {'name': 'small-tree', 'complexity': 3, 'final_train': 0.08, 'final_validation': 0.11, 'gap': 0.03, 'diagnosis': 'balanced', 'test_loss': 0.13}], 'selected': 'small-tree', 'selected_test_loss': 0.13, 'decision': 'research_candidate'})

@check("Invalid domain input is rejected", category="edge", concept='ml.bias_variance')
def invalid_input(s):
    expect.raises(ValueError, s.fn('produce_bias_variance_review'), *([], 0.1))

@check("The calculation is repeatable", category="quality", concept='ml.bias_variance')
def repeatable(s):
    first = s.call('produce_bias_variance_review', *([{'name': 'linear', 'complexity': 1, 'train_curve': [0.2, 0.18], 'validation_curve': [0.21, 0.2], 'test_loss': 0.19}, {'name': 'tree', 'complexity': 6, 'train_curve': [0.12, 0.01], 'validation_curve': [0.13, 0.1], 'test_loss': 0.18}, {'name': 'small-tree', 'complexity': 3, 'train_curve': [0.15, 0.08], 'validation_curve': [0.16, 0.11], 'test_loss': 0.13}], 0.15))
    expect.equal(first, s.call('produce_bias_variance_review', *([{'name': 'linear', 'complexity': 1, 'train_curve': [0.2, 0.18], 'validation_curve': [0.21, 0.2], 'test_loss': 0.19}, {'name': 'tree', 'complexity': 6, 'train_curve': [0.12, 0.01], 'validation_curve': [0.13, 0.1], 'test_loss': 0.18}, {'name': 'small-tree', 'complexity': 3, 'train_curve': [0.15, 0.08], 'validation_curve': [0.16, 0.11], 'test_loss': 0.13}], 0.15)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.bias_variance')
def documented(s):
    expect.true(s.has_docstring('produce_bias_variance_review'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.bias_variance')
def unchanged(s):
    s.expect_no_mutation('produce_bias_variance_review', *([{'name': 'linear', 'complexity': 1, 'train_curve': [0.2, 0.18], 'validation_curve': [0.21, 0.2], 'test_loss': 0.19}, {'name': 'tree', 'complexity': 6, 'train_curve': [0.12, 0.01], 'validation_curve': [0.13, 0.1], 'test_loss': 0.18}, {'name': 'small-tree', 'complexity': 3, 'train_curve': [0.15, 0.08], 'validation_curve': [0.16, 0.11], 'test_loss': 0.13}], 0.15))

@check("Hidden check", hidden=True, category='edge', concept='ml.learning_curves', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('produce_bias_variance_review', *([{'name': 'rigid', 'complexity': 1, 'train_curve': [0.2, 0.19], 'validation_curve': [0.22, 0.21], 'test_loss': 0.22}], 0.2)), {'curves': [{'name': 'rigid', 'complexity': 1, 'final_train': 0.19, 'final_validation': 0.21, 'gap': 0.02, 'diagnosis': 'underfitting', 'test_loss': 0.22}], 'selected': 'rigid', 'selected_test_loss': 0.22, 'decision': 'baseline'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.learning_curves', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('produce_bias_variance_review', *([{'name': 'rigid', 'complexity': 1, 'train_curve': [0.2, 0.19], 'validation_curve': [0.22, 0.21], 'test_loss': 0.22}], 0.2)), {'curves': [{'name': 'rigid', 'complexity': 1, 'final_train': 0.19, 'final_validation': 0.21, 'gap': 0.02, 'diagnosis': 'underfitting', 'test_loss': 0.22}], 'selected': 'rigid', 'selected_test_loss': 0.22, 'decision': 'baseline'})
