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

@check("Visible apply case 1", category="correctness", concept='ml.learning_paradigms')
def visible_1(s):
    nested_close(s.call('frame_department_request', *({'id': 'covenant', 'label_coverage': 'all', 'sequential_rewards': False, 'target': 'breach in 365 days', 'baseline': 'interest-cover rule', 'decision': 'prioritise review', 'prohibited_use': 'trade automatically'},)), {'id': 'covenant', 'paradigm': 'supervised', 'target': 'breach in 365 days', 'baseline': 'interest-cover rule', 'decision': 'prioritise review', 'prohibited_use': 'trade automatically', 'ready': True})

@check("Visible apply case 2", category="correctness", concept='ml.learning_paradigms')
def visible_2(s):
    nested_close(s.call('frame_department_request', *({'id': 'cluster', 'label_coverage': 'none', 'sequential_rewards': False, 'target': '', 'baseline': 'current sector grouping', 'decision': 'organise files', 'prohibited_use': 'infer quality'},)), {'id': 'cluster', 'paradigm': 'unsupervised', 'target': '', 'baseline': 'current sector grouping', 'decision': 'organise files', 'prohibited_use': 'infer quality', 'ready': True})

@check("Invalid domain input is rejected", category="edge", concept='ml.learning_paradigms')
def invalid_input(s):
    expect.raises(ValueError, s.fn('frame_department_request'), *({'id': 'broken', 'label_coverage': 'all'},))

@check("The calculation is repeatable", category="quality", concept='ml.learning_paradigms')
def repeatable(s):
    first = s.call('frame_department_request', *({'id': 'covenant', 'label_coverage': 'all', 'sequential_rewards': False, 'target': 'breach in 365 days', 'baseline': 'interest-cover rule', 'decision': 'prioritise review', 'prohibited_use': 'trade automatically'},))
    expect.equal(first, s.call('frame_department_request', *({'id': 'covenant', 'label_coverage': 'all', 'sequential_rewards': False, 'target': 'breach in 365 days', 'baseline': 'interest-cover rule', 'decision': 'prioritise review', 'prohibited_use': 'trade automatically'},)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.learning_paradigms')
def documented(s):
    expect.true(s.has_docstring('frame_department_request'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.learning_paradigms')
def unchanged(s):
    s.expect_no_mutation('frame_department_request', *({'id': 'covenant', 'label_coverage': 'all', 'sequential_rewards': False, 'target': 'breach in 365 days', 'baseline': 'interest-cover rule', 'decision': 'prioritise review', 'prohibited_use': 'trade automatically'},))

@check("Hidden check", hidden=True, category='edge', concept='ml.baselines', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('frame_department_request', *({'id': 'queue', 'label_coverage': 'some', 'sequential_rewards': True, 'target': '', 'baseline': 'fixed priority queue', 'decision': 'choose route', 'prohibited_use': 'release trade'},)), {'id': 'queue', 'paradigm': 'reinforcement', 'target': '', 'baseline': 'fixed priority queue', 'decision': 'choose route', 'prohibited_use': 'release trade', 'ready': True})
