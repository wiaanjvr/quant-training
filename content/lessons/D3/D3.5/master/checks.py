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

@check("Visible master case 1", category="correctness", concept='ml.gradient_boosting')
def visible_1(s):
    nested_close(s.call('early_stopping_selection', *([{'round': 10, 'validation_loss': 0.3, 'train_loss': 0.2}, {'round': 20, 'validation_loss': 0.2, 'train_loss': 0.12}, {'round': 30, 'validation_loss': 0.22, 'train_loss': 0.08}], 0.25, 0.15)), {'best': {'round': 20, 'validation_loss': 0.2, 'train_loss': 0.12}, 'patience': 1, 'curve': [{'round': 10, 'validation_loss': 0.3, 'train_loss': 0.2}, {'round': 20, 'validation_loss': 0.2, 'train_loss': 0.12}, {'round': 30, 'validation_loss': 0.22, 'train_loss': 0.08}], 'final_gap': 0.14, 'decision': 'research_candidate'})

@check("Invalid domain input is rejected", category="edge", concept='ml.gradient_boosting')
def invalid_input(s):
    expect.raises(ValueError, s.fn('early_stopping_selection'), *([], 0.2, 0.1))

@check("The calculation is repeatable", category="quality", concept='ml.gradient_boosting')
def repeatable(s):
    first = s.call('early_stopping_selection', *([{'round': 10, 'validation_loss': 0.3, 'train_loss': 0.2}, {'round': 20, 'validation_loss': 0.2, 'train_loss': 0.12}, {'round': 30, 'validation_loss': 0.22, 'train_loss': 0.08}], 0.25, 0.15))
    expect.equal(first, s.call('early_stopping_selection', *([{'round': 10, 'validation_loss': 0.3, 'train_loss': 0.2}, {'round': 20, 'validation_loss': 0.2, 'train_loss': 0.12}, {'round': 30, 'validation_loss': 0.22, 'train_loss': 0.08}], 0.25, 0.15)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.gradient_boosting')
def documented(s):
    expect.true(s.has_docstring('early_stopping_selection'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.gradient_boosting')
def unchanged(s):
    s.expect_no_mutation('early_stopping_selection', *([{'round': 10, 'validation_loss': 0.3, 'train_loss': 0.2}, {'round': 20, 'validation_loss': 0.2, 'train_loss': 0.12}, {'round': 30, 'validation_loss': 0.22, 'train_loss': 0.08}], 0.25, 0.15))

@check("Hidden check", hidden=True, category='edge', concept='ml.shrinkage_early_stopping', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('early_stopping_selection', *([{'round': 1, 'validation_loss': 0.4, 'train_loss': 0.05}], 0.3, 0.1)), {'best': {'round': 1, 'validation_loss': 0.4, 'train_loss': 0.05}, 'patience': 0, 'curve': [{'round': 1, 'validation_loss': 0.4, 'train_loss': 0.05}], 'final_gap': 0.35, 'decision': 'baseline'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.shrinkage_early_stopping', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('early_stopping_selection', *([{'round': 1, 'validation_loss': 0.4, 'train_loss': 0.05}], 0.3, 0.1)), {'best': {'round': 1, 'validation_loss': 0.4, 'train_loss': 0.05}, 'patience': 0, 'curve': [{'round': 1, 'validation_loss': 0.4, 'train_loss': 0.05}], 'final_gap': 0.35, 'decision': 'baseline'})
