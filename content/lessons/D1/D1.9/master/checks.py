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

@check("Visible master case 1", category="correctness", concept='ml.permutation_importance')
def visible_1(s):
    nested_close(s.call('interpret_model_evidence', *([{'name': 'payout_cover', 'baseline_loss': 0.35, 'permuted_losses': [0.41, 0.43], 'correlated_with': ['cash_conversion'], 'pdp_range': [0.5, 4.0], 'observed_min': 0.4, 'observed_max': 4.2}, {'name': 'debt', 'baseline_loss': 0.35, 'permuted_losses': [0.36, 0.38], 'correlated_with': [], 'pdp_range': [0, 3.0], 'observed_min': 0, 'observed_max': 3.1}],)), {'features': [{'name': 'payout_cover', 'importance': 0.07, 'correlated_with': ['cash_conversion'], 'out_of_support': False}, {'name': 'debt', 'importance': 0.02, 'correlated_with': [], 'out_of_support': False}], 'most_reliant': 'payout_cover', 'unstable_correlations': ['payout_cover'], 'out_of_support_features': [], 'interpretation': 'reviewable'})

@check("Invalid domain input is rejected", category="edge", concept='ml.permutation_importance')
def invalid_input(s):
    expect.raises(ValueError, s.fn('interpret_model_evidence'), *([],))

@check("The calculation is repeatable", category="quality", concept='ml.permutation_importance')
def repeatable(s):
    first = s.call('interpret_model_evidence', *([{'name': 'payout_cover', 'baseline_loss': 0.35, 'permuted_losses': [0.41, 0.43], 'correlated_with': ['cash_conversion'], 'pdp_range': [0.5, 4.0], 'observed_min': 0.4, 'observed_max': 4.2}, {'name': 'debt', 'baseline_loss': 0.35, 'permuted_losses': [0.36, 0.38], 'correlated_with': [], 'pdp_range': [0, 3.0], 'observed_min': 0, 'observed_max': 3.1}],))
    expect.equal(first, s.call('interpret_model_evidence', *([{'name': 'payout_cover', 'baseline_loss': 0.35, 'permuted_losses': [0.41, 0.43], 'correlated_with': ['cash_conversion'], 'pdp_range': [0.5, 4.0], 'observed_min': 0.4, 'observed_max': 4.2}, {'name': 'debt', 'baseline_loss': 0.35, 'permuted_losses': [0.36, 0.38], 'correlated_with': [], 'pdp_range': [0, 3.0], 'observed_min': 0, 'observed_max': 3.1}],)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.permutation_importance')
def documented(s):
    expect.true(s.has_docstring('interpret_model_evidence'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.permutation_importance')
def unchanged(s):
    s.expect_no_mutation('interpret_model_evidence', *([{'name': 'payout_cover', 'baseline_loss': 0.35, 'permuted_losses': [0.41, 0.43], 'correlated_with': ['cash_conversion'], 'pdp_range': [0.5, 4.0], 'observed_min': 0.4, 'observed_max': 4.2}, {'name': 'debt', 'baseline_loss': 0.35, 'permuted_losses': [0.36, 0.38], 'correlated_with': [], 'pdp_range': [0, 3.0], 'observed_min': 0, 'observed_max': 3.1}],))

@check("Hidden check", hidden=True, category='edge', concept='ml.interpretability_limits', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('interpret_model_evidence', *([{'name': 'roe', 'baseline_loss': 0.3, 'permuted_losses': [0.31, 0.29], 'correlated_with': [], 'pdp_range': [-0.2, 0.4], 'observed_min': 0, 'observed_max': 0.3}],)), {'features': [{'name': 'roe', 'importance': 0.0, 'correlated_with': [], 'out_of_support': True}], 'most_reliant': 'roe', 'unstable_correlations': [], 'out_of_support_features': ['roe'], 'interpretation': 'qualified'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.interpretability_limits', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('interpret_model_evidence', *([{'name': 'roe', 'baseline_loss': 0.3, 'permuted_losses': [0.31, 0.29], 'correlated_with': [], 'pdp_range': [-0.2, 0.4], 'observed_min': 0, 'observed_max': 0.3}],)), {'features': [{'name': 'roe', 'importance': 0.0, 'correlated_with': [], 'out_of_support': True}], 'most_reliant': 'roe', 'unstable_correlations': [], 'out_of_support_features': ['roe'], 'interpretation': 'qualified'})
