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

@check("Visible master case 1", category="correctness", concept='ml.learning_paradigms')
def visible_1(s):
    nested_close(s.call('frame_model_charter', *([{'id': 'cut', 'label_coverage': 'all', 'sequential_rewards': False, 'target_horizon_days': 365, 'target_event': 'cash dividend falls 25%', 'baseline': 'payout cover', 'decision': 'analyst review', 'forbidden_action': 'sell automatically'}], 'UK listed holdings', '2026-12-01')), {'population': 'UK listed holdings', 'decision_date': '2026-12-01', 'requests': [{'id': 'cut', 'paradigm': 'supervised', 'target_definition': 'cash dividend falls 25% within 365 days', 'baseline': 'payout cover', 'permitted_use': 'analyst review', 'forbidden_action': 'sell automatically', 'ready': True}]})

@check("Visible master case 2", category="correctness", concept='ml.learning_paradigms')
def visible_2(s):
    nested_close(s.call('frame_model_charter', *([{'id': 'clusters', 'label_coverage': 'none', 'sequential_rewards': False, 'target_horizon_days': None, 'target_event': '', 'baseline': 'sector groups', 'decision': 'organise research', 'forbidden_action': 'assign quality'}], 'EU companies', '2026-11-30')), {'population': 'EU companies', 'decision_date': '2026-11-30', 'requests': [{'id': 'clusters', 'paradigm': 'unsupervised', 'target_definition': '', 'baseline': 'sector groups', 'permitted_use': 'organise research', 'forbidden_action': 'assign quality', 'ready': True}]})

@check("Invalid domain input is rejected", category="edge", concept='ml.learning_paradigms')
def invalid_input(s):
    expect.raises(ValueError, s.fn('frame_model_charter'), *([], 'holdings', '2026-01-01'))

@check("The calculation is repeatable", category="quality", concept='ml.learning_paradigms')
def repeatable(s):
    first = s.call('frame_model_charter', *([{'id': 'cut', 'label_coverage': 'all', 'sequential_rewards': False, 'target_horizon_days': 365, 'target_event': 'cash dividend falls 25%', 'baseline': 'payout cover', 'decision': 'analyst review', 'forbidden_action': 'sell automatically'}], 'UK listed holdings', '2026-12-01'))
    expect.equal(first, s.call('frame_model_charter', *([{'id': 'cut', 'label_coverage': 'all', 'sequential_rewards': False, 'target_horizon_days': 365, 'target_event': 'cash dividend falls 25%', 'baseline': 'payout cover', 'decision': 'analyst review', 'forbidden_action': 'sell automatically'}], 'UK listed holdings', '2026-12-01')), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.learning_paradigms')
def documented(s):
    expect.true(s.has_docstring('frame_model_charter'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.learning_paradigms')
def unchanged(s):
    s.expect_no_mutation('frame_model_charter', *([{'id': 'cut', 'label_coverage': 'all', 'sequential_rewards': False, 'target_horizon_days': 365, 'target_event': 'cash dividend falls 25%', 'baseline': 'payout cover', 'decision': 'analyst review', 'forbidden_action': 'sell automatically'}], 'UK listed holdings', '2026-12-01'))

@check("Hidden check", hidden=True, category='edge', concept='ml.baselines', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('frame_model_charter', *([{'id': 'bad-target', 'label_coverage': 'all', 'sequential_rewards': False, 'target_horizon_days': None, 'target_event': '', 'baseline': 'prior', 'decision': 'flag review', 'forbidden_action': 'trade'}], 'holdings', '2026-01-01')), {'population': 'holdings', 'decision_date': '2026-01-01', 'requests': [{'id': 'bad-target', 'paradigm': 'supervised', 'target_definition': '', 'baseline': 'prior', 'permitted_use': 'flag review', 'forbidden_action': 'trade', 'ready': False}]})

@check("Hidden check", hidden=True, category='numerical', concept='ml.baselines', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_2(s):
    nested_close(s.call('frame_model_charter', *([{'id': 'routing', 'label_coverage': 'none', 'sequential_rewards': True, 'target_horizon_days': None, 'target_event': '', 'baseline': 'fixed queue', 'decision': '', 'forbidden_action': 'release payment'}], 'messages', '2026-01-01')), {'population': 'messages', 'decision_date': '2026-01-01', 'requests': [{'id': 'routing', 'paradigm': 'reinforcement', 'target_definition': '', 'baseline': 'fixed queue', 'permitted_use': '', 'forbidden_action': 'release payment', 'ready': False}]})
